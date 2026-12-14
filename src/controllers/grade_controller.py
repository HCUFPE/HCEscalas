from typing import Optional, List, Dict, Any
import calendar
from datetime import date, datetime
from fastapi import HTTPException
from sqlalchemy import select, and_, extract
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.providers.grade_provider import GradeProvider
from src.providers.funcionario_provider import FuncionarioProvider
from src.providers.gerencia_provider import GerenciaProvider
from src.models.grade import Grade
from src.models.feriado import Feriado
from src.models.escala import Escala
from src.models.legenda import Legenda
from src.helpers.audit_helper import registrar_log

import unicodedata

def _normalize_text(text: str) -> str:
    if not text:
        return ""
    nfkd = unicodedata.normalize('NFKD', text)
    return "".join([c for c in nfkd if not unicodedata.combining(c)]).upper().strip()

def _is_cargo_medico(nome: str) -> bool:
    norm = _normalize_text(nome)
    return "MEDICO" in norm

def _is_cargo_assistencial(nome: str) -> bool:
    norm = _normalize_text(nome)
    # Lista abrangente normalizada sem acentos
    assistenciais = [
        "ENFERMEIR",
        "TEC. ENFERMAGEM",
        "TEC ENFERMAGEM",
        "TEC. DE ENFERMAGEM",
        "TEC DE ENFERMAGEM",
        "TEC. EM ENFERMAGEM",
        "TEC EM ENFERMAGEM",
        "TECNICO EM ENFERMAGEM",
        "TECNICO DE ENFERMAGEM",
        "TECNICO ENFERMAGEM",
        "AUXILIAR DE ENFERMAGEM",
        "AUXILIAR EM ENFERMAGEM",
        "AUXILIAR ENFERMAGEM",
        "ENFERMAGEM",
        "FISIOTERAP",
        "MEDICO",
        "ODONTOLOG",
        "DENTISTA",
        "PSICOLOG",
        "NUTRICION",
        "FONOAUDIOLOG",
        "TERAPEUTA OCUPACIONAL",
        "ASSISTENTE SOCIAL",
        "BIOMEDIC",
        "FARMACEUTIC",
        "BIOLOGO",
        "TERAPIA OCUPACIONAL",
        "TECNICO EM RADIOLOGIA",
        "TECNICO DE RADIOLOGIA",
        "RADIOLOGIA",
        "TECNICO EM NUTRICAO",
        "TECNICO DE NUTRICAO",
        "TECNICO EM FARMACIA",
        "TECNICO DE FARMACIA",
        "TECNICO EM ANALISES CLINICAS",
        "TECNICO DE ANALISES CLINICAS",
        "TECNICO EM LABORATORIO",
        "TECNICO DE LABORATORIO"
    ]
    return any(a in norm for a in assistenciais)

class GradeController:
    STATUS_AVALIACAO_DIVGP = ("Aguardando_DIVGP", "Em_Analise_DIVGP", "Aprovada")
    STATUS_EXCLUSIVOS_DIVGP = ("Em_Analise_DIVGP", "Aprovada", "Publicada")
    STATUS_DEVOLVIDA = ("Devolvida", "Devolvida_Correcao")
    STATUS_EDITAVEL_POSTO = ("", "Pendente", "Sem Escala", "Rascunho", "Em_Elaboracao", "Em elaboração")

    @staticmethod
    def _garantir_nao_publicada(grade):
        if grade and grade.status == "Publicada":
            raise HTTPException(
                status_code=400,
                detail="Esta escala já foi publicada e é definitiva: o status não pode mais ser alterado."
            )

    @staticmethod
    def _garantir_permissao_status_divgp(grade, is_admin: bool, acao: str = "alterar o status desta escala"):
        GradeController._garantir_nao_publicada(grade)
        if grade and grade.status in GradeController.STATUS_AVALIACAO_DIVGP and not is_admin:
            raise HTTPException(
                status_code=403,
                detail=(
                    f"Acesso negado: esta escala já foi encaminhada para avaliação da DIVGP ({grade.status}). "
                    f"Somente a DIVGP pode {acao} ou devolvê-la para ajustes na unidade de origem."
                )
            )

    @staticmethod
    def _garantir_permissao_posto(grade, scope: Dict[str, Any], acao: str = "editar esta escala"):
        if scope and not scope.get("is_admin") and scope.get("nivel") == "POSTO":
            st = (grade.status or "").strip() if grade else ""
            if st and st not in GradeController.STATUS_EDITAVEL_POSTO:
                raise HTTPException(
                    status_code=403,
                    detail=(
                        f"Acesso negado: o perfil de Posto de Serviço só pode {acao} quando a escala está "
                        f"em 'Em elaboração' ou sem status. Status atual: {st} (somente visualização)."
                    )
                )

    @staticmethod
    async def _validar_bloqueio_ferias(
        session: AsyncSession,
        funcionario_id: int,
        mes: int,
        ano: int,
        dias: Optional[List[dict]]
    ) -> List[dict]:
        """
        Impede a inclusão de escala de trabalho em datas compreendidas no período de férias vigente
        do colaborador (considerando data_inicio e data_fim cadastradas) e garante a marcação 'FE'
        nos dias compreendidos nas férias.
        """
        _, last_day = calendar.monthrange(ano, mes)
        start_of_month = date(ano, mes, 1)
        end_of_month = date(ano, mes, last_day)

        func = await FuncionarioProvider.get_by_id(session, funcionario_id)
        if not func or not getattr(func, "ferias", None):
            return dias or []

        ferias_vigentes = [
            f for f in func.ferias
            if f.data_inicio <= end_of_month and f.data_fim >= start_of_month
        ]
        if not ferias_vigentes:
            return dias or []

        dias_list = list(dias or [])
        dias_map = {int(d.get("dia", 0)): d for d in dias_list if d.get("dia")}

        for dia_num, d in list(dias_map.items()):
            if not (1 <= dia_num <= last_day):
                continue
            dia_dt = date(ano, mes, dia_num)
            feria_match = next((f for f in ferias_vigentes if f.data_inicio <= dia_dt <= f.data_fim), None)
            if feria_match:
                sigla = (d.get("legenda_sigla") or "").strip().upper()
                if sigla and sigla not in ("FE", "FERIAS", "FÉRIAS") and not sigla.startswith("FE"):
                    ini_str = feria_match.data_inicio.strftime("%d/%m/%Y")
                    fim_str = feria_match.data_fim.strftime("%d/%m/%Y")
                    data_str = dia_dt.strftime("%d/%m/%Y")
                    raise HTTPException(
                        status_code=400,
                        detail=(
                            f"Não é permitida a inclusão da escala '{sigla}' na data {data_str}, "
                            f"pois o colaborador {func.nome} encontra-se em período de férias vigente "
                            f"({ini_str} a {fim_str})."
                        )
                    )

        # Garantir que as datas do mês compreendidas nas férias vigentes (exceto domingos) contenham a marcação 'FE'
        for dia_num in range(1, last_day + 1):
            dia_dt = date(ano, mes, dia_num)
            if any(f.data_inicio <= dia_dt <= f.data_fim for f in ferias_vigentes):
                if dia_dt.weekday() == 6:
                    # Não colocar FE no domingo; remove caso tenha sido enviado
                    if dia_num in dias_map:
                        dias_list = [x for x in dias_list if int(x.get("dia", 0)) != dia_num]
                        dias_map.pop(dia_num, None)
                    continue
                if dia_num in dias_map:
                    dias_map[dia_num]["legenda_sigla"] = "FE"
                    dias_map[dia_num]["escala_id"] = None
                    dias_map[dia_num]["descricao"] = "Férias"
                else:
                    novo_dia = {
                        "dia": dia_num,
                        "escala_id": None,
                        "legenda_sigla": "FE",
                        "descricao": "Férias"
                    }
                    dias_list.append(novo_dia)
                    dias_map[dia_num] = novo_dia

        dias_list.sort(key=lambda x: int(x.get("dia", 0)))
        return dias_list

    @staticmethod
    async def _validar_regras_escala(
        session: AsyncSession,
        funcionario_id: int,
        dias: Optional[List[dict]],
        unidade_id: Optional[int] = None,
        posto_id: Optional[int] = None,
        mes: Optional[int] = None,
        ano: Optional[int] = None,
        grade_id_atual: Optional[int] = None
    ):
        if not dias:
            return

        func = await FuncionarioProvider.get_by_id(session, funcionario_id)
        if not func or not func.cargo:
            return

        cargo_nome = func.cargo.nome
        is_medico = _is_cargo_medico(cargo_nome)
        is_assistencial = _is_cargo_assistencial(cargo_nome)

        # 1. Validar duplicidade de lançamento no mesmo dia dentro da própria grade enviada
        dias_vistos = set()
        for d in (dias or []):
            dia_val = d.get("dia")
            sig_val = (d.get("legenda_sigla") or "").strip()
            if dia_val is not None and sig_val:
                dia_int = int(dia_val)
                if dia_int in dias_vistos:
                    raise HTTPException(
                        status_code=400,
                        detail=f"Duplicidade no mesmo dia: o dia {dia_int:02d} possui mais de um lançamento na escala de {func.nome}."
                    )
                dias_vistos.add(dia_int)

        # Normalizar códigos legados de abono (AB, AB4, AB6, AB8, AB12D, AB12N) para o código único 'ABONO'
        for d in (dias or []):
            sig_raw = (d.get("legenda_sigla") or "").strip().upper()
            if sig_raw == "AB" or sig_raw.startswith("AB"):
                d["legenda_sigla"] = "ABONO"
                if not d.get("descricao"):
                    d["descricao"] = "Abono"

        # Buscar todas as escalas e legendas utilizadas nos dias informados
        siglas = list({(d.get("legenda_sigla") or "").strip().upper() for d in dias if d.get("legenda_sigla") and (d.get("legenda_sigla") or "").strip()})
        if not siglas:
            return

        stmt_esc = select(Escala)
        res_esc = await session.execute(stmt_esc)
        all_escalas = res_esc.scalars().all()
        escalas = {}
        codigos_validos_db = set()
        for e in all_escalas:
            if e.sigla:
                s_up = e.sigla.strip().upper()
                escalas[s_up] = e
                codigos_validos_db.add(s_up)
            if e.codigo:
                c_up = e.codigo.strip().upper()
                if c_up not in escalas:
                    escalas[c_up] = e
                codigos_validos_db.add(c_up)

        stmt_leg = select(Legenda)
        res_leg = await session.execute(stmt_leg)
        for leg in res_leg.scalars().all():
            if leg.sigla:
                codigos_validos_db.add(leg.sigla.strip().upper())

        codigos_padrao_sistema = (
            set(GradeProvider.TURNOS_DIARISTA_MAP.keys())
            | set(GradeProvider.TURNOS_PLANTONISTA_MAP.keys())
            | {
                "FE", "FERIAS", "FÉRIAS", "FR", "FD", "FD0", "FD6", "FD8", "FER", "FERIADO",
                "F", "FOLGA", "RC", "RECESSO", "ABONO", "AB", "LM", "LP", "LIC", "A", "AF", "FJ", "PC1",
                "CH", "CH1", "CH2", "CH4", "CH6", "CH8", "CH10", "CH12", "CH12D", "CH12N", "CH24", "AC"
            }
        )

        # Buscar outras grades do colaborador no mesmo mês/ano para validar duplicidade no mesmo dia entre unidades/postos
        outras_grades_dias_map: Dict[int, List[Dict[str, Any]]] = {}
        if mes and ano:
            stmt_outras = (
                select(Grade)
                .options(selectinload(Grade.dias), selectinload(Grade.uorg), selectinload(Grade.posto))
                .where(
                    and_(
                        Grade.funcionario_id == funcionario_id,
                        Grade.mes == int(mes),
                        Grade.ano == int(ano)
                    )
                )
            )
            res_outras = await session.execute(stmt_outras)
            for og in res_outras.scalars().all():
                if grade_id_atual and og.id == grade_id_atual:
                    continue
                if not grade_id_atual and unidade_id and og.uorg_id == int(unidade_id) and (posto_id is None or og.posto_id == int(posto_id)):
                    continue
                unid_label = (
                    og.posto.nome if (og.posto and og.posto.nome)
                    else (og.uorg.nome if (og.uorg and og.uorg.nome) else f"Unidade #{og.uorg_id}")
                )
                for od in og.dias:
                    od_sig = (od.legenda_sigla or "").strip().upper()
                    if od_sig and od_sig not in ("F", "FOLGA", "FR", "FD", "FD0", "FER", "FERIADO", "FE", "FERIAS", "FÉRIAS"):
                        outras_grades_dias_map.setdefault(od.dia, []).append({
                            "sigla": od_sig,
                            "unidade_nome": unid_label
                        })

        for dia in dias:
            sigla_raw = (dia.get("legenda_sigla") or "").strip()
            if not sigla_raw:
                continue
            sigla_up = sigla_raw.upper()
            dia_num = int(dia.get("dia", 0))

            # 2. Validar Código de Escala Inexistente (5.2: Impedir lançamento)
            is_known = (
                sigla_up in codigos_validos_db
                or sigla_up in codigos_padrao_sistema
                or sigla_up.startswith("FOLGA")
                or sigla_up.startswith("CH")
            )
            if not is_known:
                raise HTTPException(
                    status_code=400,
                    detail=(
                        f"Código de escala inexistente: o código '{sigla_raw}' (dia {dia_num:02d}) não está cadastrado "
                        f"na tabela de códigos de escala ou legendas do sistema."
                    )
                )

            # 3. Validar Código Incompatível com o Cargo (5.2: Alertar ou impedir)
            escala = escalas.get(sigla_up)
            sigla_lower = sigla_up.lower()

            if sigla_lower.startswith("dn") or sigla_up in ("PM1", "P24", "24H", "SOB24"):
                if not is_medico:
                    raise HTTPException(
                        status_code=400,
                        detail=f"Código incompatível: a escala '{sigla_up}' (Plantão 24h) é permitida apenas para médicos. Cargo atual: {cargo_nome}."
                    )
            elif (
                sigla_lower.startswith("d")
                or sigla_lower.startswith("n")
                or (escala and getattr(escala, "apenas_assistenciais", False))
            ) and sigla_up not in ("D8", "ADM"):
                if not is_assistencial:
                    raise HTTPException(
                        status_code=400,
                        detail=f"Código incompatível: a escala '{sigla_up}' é permitida apenas para profissionais assistenciais. Cargo atual: {cargo_nome}."
                    )

            # 4. Validar Duplicidade no Mesmo Dia em outra unidade/lotação (5.2: Impedir ou alertar conforme regra)
            if dia_num in outras_grades_dias_map and sigla_up not in ("F", "FOLGA", "FR", "FD", "FD0", "FER", "FERIADO", "FE", "FERIAS", "FÉRIAS"):
                for conflito in outras_grades_dias_map[dia_num]:
                    outro_sig = conflito["sigla"]
                    outra_unid = conflito["unidade_nome"]
                    # Impede o mesmo turno no mesmo dia ou plantão que exceda 24h no mesmo dia civil
                    h_atual = GradeProvider.calcular_horas_turno(sigla_up, escala, horas_diarista=6.0)
                    h_outro = GradeProvider.calcular_horas_turno(outro_sig, escalas.get(outro_sig), horas_diarista=6.0)
                    if sigla_up == outro_sig or (h_atual + h_outro > 24.0):
                        raise HTTPException(
                            status_code=400,
                            detail=(
                                f"Duplicidade no mesmo dia: o colaborador {func.nome} já possui o turno '{outro_sig}' "
                                f"alocado no dia {dia_num:02d}/{int(mes):02d}/{ano} em '{outra_unid}', conflitando com o lançamento '{sigla_up}'."
                            )
                        )

    @staticmethod
    def _exigir_carga_horaria_informada(grade) -> float:
        """
        Garante que a escala possua Carga Horária mensal informada (> 0) antes de permitir envio/aprovação/publicação.
        """
        ch_inf = getattr(grade, "carga_horaria_informada", None)
        if ch_inf is None or float(ch_inf) <= 0:
            nome_func = grade.funcionario.nome if getattr(grade, "funcionario", None) else f"ID {grade.funcionario_id}"
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Não é possível enviar a escala de {nome_func}: a Carga Horária mensal não foi informada. "
                    f"Abra a escala do colaborador e informe a Carga Horária antes de enviar."
                )
            )
        return round(float(ch_inf), 1)

    @staticmethod
    async def _validar_carga_horaria(
        session: AsyncSession,
        funcionario_id: int,
        unidade_id: int,
        mes: int,
        ano: int,
        dias: Optional[List[dict]],
        permitir_excedente: bool = False,
        exigir_carga_completa_ou_justificativa: bool = False,
        observacao: Optional[str] = None,
        posto_id: Optional[int] = None,
        grade_id_atual: Optional[int] = None,
        carga_horaria_informada: Optional[float] = None
    ):
        """
        Compara exclusivamente a carga horária calculada (soma dos turnos nos dias)
        com a carga horária informada na escala (não compara com a carga contratual).
        """
        if carga_horaria_informada is None or float(carga_horaria_informada) <= 0:
            return
        carga_referencia = round(float(carga_horaria_informada), 1)

        if (dias is None or len(dias) == 0) and not exigir_carga_completa_ou_justificativa:
            return

        func = await FuncionarioProvider.get_by_id(session, funcionario_id)
        if not func:
            return

        carga_semanal = getattr(func, "carga_horaria", None) or 40
        _, last_day = calendar.monthrange(ano, mes)

        # Feriados no mês
        stmt_feriados = select(Feriado).where(
            and_(
                extract('year', Feriado.data) == ano,
                extract('month', Feriado.data) == mes
            )
        )
        res_fer = await session.execute(stmt_feriados)
        feriados_mes = res_fer.scalars().all()
        feriados_oficiais_dias = {
            f.data.day
            for f in feriados_mes
            if GradeProvider.is_feriado_oficial(f.tipo, f.nome)
        }
        vinculo_nome = func.vinculo.nome if getattr(func, "vinculo", None) else None
        regime_regra = GradeProvider.obter_regime_regra_mensal(carga_semanal, vinculo_nome)

        escala_sigla = func.escala.sigla.upper() if func.escala and func.escala.sigla else ""
        escala_codigo = func.escala.codigo.upper() if func.escala and func.escala.codigo else ""
        is_diarista = (
            (func.escala and not func.escala.apenas_assistenciais)
            or any(term in escala_sigla for term in ["DIARISTA", "5X2", "ADM", "SEG-SEX", "40H", "30H", "20H"])
            or ("DIARISTA" in escala_codigo)
        )

        # Calcular horas em outros postos/unidades do colaborador no mesmo mês/ano
        stmt_outras = select(Grade).options(selectinload(Grade.dias)).where(
            and_(
                Grade.funcionario_id == funcionario_id,
                Grade.mes == mes,
                Grade.ano == ano
            )
        )
        res_outras = await session.execute(stmt_outras)
        outras_grades = [
            og for og in res_outras.scalars().all()
            if (grade_id_atual and og.id != grade_id_atual)
            or (
                not grade_id_atual
                and (
                    og.uorg_id != unidade_id
                    or (posto_id is not None and og.posto_id is not None and og.posto_id != int(posto_id))
                )
            )
        ]

        todas_siglas = [d.get("legenda_sigla") for d in dias if d.get("legenda_sigla")]
        for og in outras_grades:
            todas_siglas.extend([od.legenda_sigla for od in og.dias if od.legenda_sigla])

        if regime_regra is not None:
            horas_diarista = 0.0
            is_diarista = False
        else:
            horas_diarista = GradeProvider.obter_horas_diarista_colaborador(
                todas_siglas, escala_sigla, carga_semanal
            )
            if horas_diarista > 0:
                is_diarista = True
            elif any((s or "").strip().upper() in GradeProvider.TURNOS_PLANTONISTA_MAP for s in todas_siglas):
                is_diarista = False
            elif is_diarista:
                horas_diarista = round(carga_semanal / 5.0, 1)

        if regime_regra == "ASSISTENCIAL_24H":
            horas_ferias_padrao = 4.0
        elif regime_regra in ("EBSERH_6H_SEG_SAB", "RJU_6H_SEG_SEX"):
            horas_ferias_padrao = 6.0
        else:
            horas_ferias_padrao = (
                horas_diarista if horas_diarista > 0 else round(carga_semanal / 5.0, 1)
            )
        horas_abono_padrao = GradeProvider.obter_horas_abono_colaborador(
            siglas=todas_siglas,
            escala_padrao=escala_sigla,
            carga_horaria_semanal=carga_semanal,
            horas_diarista=horas_diarista
        )

        # Calcular horas na grade sendo salva/alterada e nos dias úteis trabalhados
        horas_por_dia = {}
        horas_grade = 0.0
        for d in dias:
            sig = d.get("legenda_sigla")
            if sig:
                dia_num = int(d.get("dia", 0))
                is_valid_day = (1 <= dia_num <= last_day)
                dia_weekday = date(ano, mes, dia_num).weekday() if is_valid_day else 6
                is_dia_util_semana = (is_valid_day and dia_weekday < 5)
                if regime_regra == "ASSISTENCIAL_24H":
                    horas_ferias_dia = 4.0 if (is_valid_day and dia_weekday < 6 and dia_num not in feriados_oficiais_dias) else 0.0
                elif regime_regra == "EBSERH_6H_SEG_SAB":
                    horas_ferias_dia = 6.0 if (is_valid_day and dia_weekday < 6 and dia_num not in feriados_oficiais_dias) else 0.0
                elif regime_regra == "RJU_6H_SEG_SEX":
                    horas_ferias_dia = 6.0 if (is_valid_day and dia_weekday < 5 and dia_num not in feriados_oficiais_dias) else 0.0
                else:
                    horas_ferias_dia = horas_ferias_padrao if is_dia_util_semana else 0.0
                h = GradeProvider.calcular_horas_turno(
                    sig,
                    horas_diarista=horas_diarista,
                    horas_ferias_dia=horas_ferias_dia,
                    is_dia_util_semana=is_dia_util_semana,
                    horas_abono_dia=horas_abono_padrao
                )
                horas_grade += h
                if dia_num:
                    horas_por_dia[dia_num] = horas_por_dia.get(dia_num, 0.0) + h

        dias_ferias_atual = {
            int(d.get("dia", 0))
            for d in dias
            if d.get("legenda_sigla") and str(d.get("legenda_sigla")).strip().upper() in ("FE", "FERIAS", "FÉRIAS")
        }
        horas_outras = 0.0
        for og in outras_grades:
            for od in og.dias:
                if od.legenda_sigla:
                    if od.dia in dias_ferias_atual or od.legenda_sigla.strip().upper() in ("FE", "FERIAS", "FÉRIAS"):
                        continue
                    is_valid_day = (1 <= od.dia <= last_day)
                    dia_weekday = date(ano, mes, od.dia).weekday() if is_valid_day else 6
                    is_dia_util_semana = (is_valid_day and dia_weekday < 5)
                    if regime_regra == "ASSISTENCIAL_24H":
                        horas_ferias_dia = 4.0 if (is_valid_day and dia_weekday < 6 and od.dia not in feriados_oficiais_dias) else 0.0
                    elif regime_regra == "EBSERH_6H_SEG_SAB":
                        horas_ferias_dia = 6.0 if (is_valid_day and dia_weekday < 6 and od.dia not in feriados_oficiais_dias) else 0.0
                    elif regime_regra == "RJU_6H_SEG_SEX":
                        horas_ferias_dia = 6.0 if (is_valid_day and dia_weekday < 5 and od.dia not in feriados_oficiais_dias) else 0.0
                    else:
                        horas_ferias_dia = horas_ferias_padrao if is_dia_util_semana else 0.0
                    h = GradeProvider.calcular_horas_turno(
                        od.legenda_sigla,
                        horas_diarista=horas_diarista,
                        horas_ferias_dia=horas_ferias_dia,
                        is_dia_util_semana=is_dia_util_semana,
                        horas_abono_dia=horas_abono_padrao
                    )
                    horas_outras += h
                    horas_por_dia[od.dia] = horas_por_dia.get(od.dia, 0.0) + h

        total_acumulado = round(horas_grade + horas_outras, 1)

        if total_acumulado > carga_referencia and not permitir_excedente:
            excedente = round(total_acumulado - carga_referencia, 1)
            raise HTTPException(
                status_code=400,
                detail=f"A carga horária calculada totaliza {total_acumulado:.1f}h e ultrapassa a carga horária informada de {carga_referencia:.1f}h do colaborador {func.nome}. Excedente: +{excedente:.1f}h."
            )

        if exigir_carga_completa_ou_justificativa:
            saldo_faltante = round(carga_referencia - total_acumulado, 1)
            tem_justificativa = bool(observacao and len(observacao.strip()) >= 3)
            if saldo_faltante > 0 and not tem_justificativa:
                raise HTTPException(
                    status_code=400,
                    detail=(
                        f"Divergência de carga horária não justificada: a escala de {func.nome} "
                        f"possui {total_acumulado:.1f}h calculadas para a carga horária informada de {carga_referencia:.1f}h (faltam {saldo_faltante:.1f}h). "
                        f"Complete os turnos da escala ou registre uma justificativa no campo 'Observações' antes de enviar para aprovação."
                    )
                )

    @staticmethod
    async def _validar_escopo_usuario(
        session: AsyncSession,
        username: Optional[str],
        user_groups: Optional[List[str]] = None,
        is_admin: bool = False,
        unidade_id: Optional[int] = None,
        posto_id: Optional[int] = None,
        acao: str = "lançar e gerenciar escalas"
    ) -> Dict[str, Any]:
        """
        Garante que chefes de unidade ou supervisores de posto só consigam visualizar, lançar,
        editar, copiar ou excluir escalas da(s) unidade(s)/posto(s) sob sua gestão.
        Administradores/DIVGP têm acesso irrestrito.
        """
        if is_admin or not username:
            return {"is_admin": True, "nivel": "DIVGP_ADMIN", "uorg_ids": None, "posto_ids": None}

        scope = await GerenciaProvider.get_user_scope(session, username, user_groups)
        if scope.get("is_admin"):
            return scope

        allowed_uorgs = set(scope.get("uorg_ids") or [])
        if unidade_id is not None:
            if not allowed_uorgs or int(unidade_id) not in allowed_uorgs:
                raise HTTPException(
                    status_code=403,
                    detail=f"Acesso negado: você só tem permissão para {acao} da sua unidade."
                )

        if posto_id is not None and scope.get("nivel") == "POSTO":
            allowed_postos = set(scope.get("posto_ids") or [])
            if allowed_postos and int(posto_id) not in allowed_postos:
                raise HTTPException(
                    status_code=403,
                    detail=f"Acesso negado: você só tem permissão para {acao} do seu posto de serviço."
                )

        return scope

    @staticmethod
    async def get_matrix(
        session: AsyncSession,
        unidade_id: Optional[int],
        mes: int,
        ano: int,
        cargo_id: Optional[int] = None,
        search_term: Optional[str] = None,
        status_filter: Optional[str] = None,
        apenas_publicadas: bool = False,
        posto_id: Optional[int] = None,
        incluir_subordinadas: bool = True,
        username: Optional[str] = None,
        user_groups: Optional[List[str]] = None,
        is_admin: bool = False
    ) -> List[Dict[str, Any]]:
        if mes < 1 or mes > 12:
            raise HTTPException(status_code=400, detail="Mês inválido. O mês deve estar entre 1 e 12.")
        if ano < 2000 or ano > 2100:
            raise HTTPException(status_code=400, detail="Ano inválido.")

        scope = await GradeController._validar_escopo_usuario(
            session=session,
            username=username,
            user_groups=user_groups,
            is_admin=is_admin,
            unidade_id=unidade_id,
            posto_id=posto_id,
            acao="visualizar escalas"
        )

        allowed_uorgs_set = None
        allowed_postos_set = None
        if not scope.get("is_admin"):
            allowed_uorgs_list = list(scope.get("uorg_ids") or [])
            if not allowed_uorgs_list:
                return []
            allowed_uorgs_set = set(allowed_uorgs_list)
            if unidade_id is None and len(allowed_uorgs_list) == 1:
                unidade_id = allowed_uorgs_list[0]
                incluir_subordinadas = False
            if scope.get("nivel") == "POSTO":
                allowed_postos_list = list(scope.get("posto_ids") or [])
                if not allowed_postos_list:
                    return []
                allowed_postos_set = set(allowed_postos_list)
                if posto_id is None and len(allowed_postos_list) == 1:
                    posto_id = allowed_postos_list[0]

        rows = await GradeProvider.get_matrix_data(
            session=session,
            unidade_id=unidade_id,
            mes=mes,
            ano=ano,
            cargo_id=cargo_id,
            search_term=search_term,
            status_filter=status_filter,
            apenas_publicadas=apenas_publicadas,
            posto_id=posto_id,
            incluir_subordinadas=incluir_subordinadas
        )

        if allowed_uorgs_set is not None:
            rows = [r for r in rows if r.get("unidade_id") in allowed_uorgs_set]
        if allowed_postos_set is not None and posto_id is None:
            rows = [
                r for r in rows
                if (r.get("posto_id") in allowed_postos_set)
                or any(l.get("posto_id") in allowed_postos_set for l in (r.get("lotacoes_info") or []))
            ]

        return rows

    @staticmethod
    async def get_resumo_lote(
        session: AsyncSession,
        unidade_id: Optional[int],
        mes: int,
        ano: int,
        username: Optional[str] = None,
        user_groups: Optional[List[str]] = None,
        is_admin: bool = False,
        posto_id: Optional[int] = None,
        cargo_id: Optional[int] = None,
        status_filter: Optional[str] = None,
        apenas_publicadas: bool = False,
        search_term: Optional[str] = None,
        incluir_subordinadas: bool = False
    ) -> Dict[str, Any]:
        """
        Analisa o conjunto de escalas correspondente aos filtros ativos da tela de Gerenciamento de Escala
        (unidade, subordinadas, posto, categoria/cargo, status, busca) para Controle de Envio/Publicação em Lote.
        """
        if mes < 1 or mes > 12 or ano < 2000 or ano > 2100:
            raise HTTPException(status_code=400, detail="Mês ou ano inválido.")

        allowed_uorgs_set = None
        allowed_postos_set = None
        modo_posto_informativo = False
        if username:
            scope = await GradeController._validar_escopo_usuario(
                session=session,
                username=username,
                user_groups=user_groups,
                is_admin=is_admin,
                unidade_id=unidade_id,
                posto_id=posto_id,
                acao="conferir o lote"
            )
            if not scope.get("is_admin"):
                allowed_uorgs_list = list(scope.get("uorg_ids") or [])
                if allowed_uorgs_list:
                    allowed_uorgs_set = set(allowed_uorgs_list)
                    if unidade_id is None and len(allowed_uorgs_list) == 1:
                        unidade_id = allowed_uorgs_list[0]
                        incluir_subordinadas = False
                if scope.get("nivel") == "POSTO":
                    modo_posto_informativo = True
                    allowed_postos_list = list(scope.get("posto_ids") or [])
                    allowed_postos_set = set(allowed_postos_list)
                    if posto_id is None and len(allowed_postos_list) == 1:
                        posto_id = allowed_postos_list[0]

        unidade_tem_postos_servico = (
            await GerenciaProvider.unidade_tem_postos_servico(session, unidade_id)
            if unidade_id is not None
            else (posto_id is not None)
        )

        rows = await GradeProvider.get_matrix_data(
            session=session,
            unidade_id=unidade_id,
            mes=mes,
            ano=ano,
            cargo_id=cargo_id,
            search_term=search_term,
            status_filter=status_filter,
            apenas_publicadas=apenas_publicadas,
            posto_id=posto_id,
            incluir_subordinadas=incluir_subordinadas if unidade_id is not None else False
        )
        if allowed_uorgs_set is not None:
            rows = [r for r in rows if r.get("unidade_id") in allowed_uorgs_set]
        if allowed_postos_set is not None and posto_id is None:
            rows = [
                r for r in rows
                if (r.get("posto_id") in allowed_postos_set)
                or any(l.get("posto_id") in allowed_postos_set for l in (r.get("lotacoes_info") or []))
            ]
        total_colaboradores = len(rows)
        sem_escala = []
        divergentes_ch = []
        todas_divergencias_ch = []
        colaboradores_ferias = []
        pendencias_revisao = []
        pendencias_impeditivas = []
        escalas_incompletas = []
        devolvidas = []
        publicadas = []
        prontas_envio = []
        total_escalas_preenchidas = 0

        for r in rows:
            status = r.get("grade_status") or "Pendente"
            has_turnos = (r.get("total_horas_escaladas", 0) > 0) or any(
                d.get("sigla") or d.get("is_ferias") or d.get("is_outra_unidade")
                for d in (r.get("dias") or [])
            )

            # 1. Colaboradores com férias no mês
            if r.get("is_ferias_mes"):
                periodos_str = ", ".join(
                    f"{p.get('data_inicio', '')} a {p.get('data_fim', '')}"
                    for p in (r.get("ferias_periodos") or [])
                )
                colaboradores_ferias.append({
                    "funcionario_id": r["funcionario_id"],
                    "matricula": r["matricula"],
                    "nome": r["nome"],
                    "cargo": r["cargo"],
                    "grade_id": r.get("grade_id"),
                    "status": status,
                    "periodos": periodos_str or "Férias no mês",
                    "ferias_periodos": r.get("ferias_periodos") or []
                })

            # 2. Escalas pendentes vs preenchidas
            if not r.get("grade_id") or status == "Pendente" or not has_turnos:
                motivo_pend = "Sem escala cadastrada" if not r.get("grade_id") else "Escala sem dias/turnos preenchidos"
                sem_escala.append({
                    "funcionario_id": r["funcionario_id"],
                    "matricula": r["matricula"],
                    "nome": r["nome"],
                    "cargo": r["cargo"],
                    "motivo": motivo_pend
                })
                continue

            total_escalas_preenchidas += 1

            # Verificar alerta de escala parcialmente preenchida (dias sem lançamento)
            if r.get("escala_incompleta_dias"):
                escalas_incompletas.append({
                    "grade_id": r["grade_id"],
                    "funcionario_id": r["funcionario_id"],
                    "matricula": r["matricula"],
                    "nome": r["nome"],
                    "cargo": r["cargo"],
                    "dias_preenchidos": r.get("dias_preenchidos_count", 0),
                    "total_dias_mes": r.get("total_dias_mes", 30),
                    "dias_sem_lancamento": r.get("dias_sem_lancamento_count", 0),
                    "motivo": f"{r.get('dias_preenchidos_count', 0)}/{r.get('total_dias_mes', 30)} dias preenchidos ({r.get('dias_sem_lancamento_count', 0)} dia(s) em branco)"
                })

            # 3. Pendências de revisão (escalas aguardando revisão, em revisão, em elaboração ou devolvidas)
            if status in ("Rascunho", "Em_Elaboracao", "Enviada_Superior", "Enviada", "Aguardando_Revisao", "Em_Revisao", "Devolvida", "Devolvida_Correcao"):
                etapa_label = {
                    "Rascunho": "Em elaboração (aguardando envio à chefia)" if unidade_tem_postos_servico else "Em elaboração (aguardando envio à DIVGP)",
                    "Em_Elaboracao": "Em elaboração (aguardando envio à chefia)" if unidade_tem_postos_servico else "Em elaboração (aguardando envio à DIVGP)",
                    "Enviada_Superior": "Aguardando revisão da chefia da unidade",
                    "Enviada": "Aguardando revisão da chefia da unidade",
                    "Aguardando_Revisao": "Aguardando revisão da chefia da unidade",
                    "Em_Revisao": "Em revisão pela chefia da unidade",
                    "Devolvida": "Devolvida para correção",
                    "Devolvida_Correcao": "Devolvida para correção"
                }.get(status, status)
                pendencias_revisao.append({
                    "grade_id": r["grade_id"],
                    "funcionario_id": r["funcionario_id"],
                    "matricula": r["matricula"],
                    "nome": r["nome"],
                    "cargo": r["cargo"],
                    "status": status,
                    "etapa": etapa_label,
                    "justificativa_devolucao": r.get("justificativa_devolucao") or r.get("observacao")
                })

            if status == "Publicada":
                publicadas.append({
                    "grade_id": r["grade_id"],
                    "funcionario_id": r["funcionario_id"],
                    "nome": r["nome"],
                    "status": status
                })
                continue

            if status in ("Devolvida", "Devolvida_Correcao"):
                devolvidas.append({
                    "grade_id": r["grade_id"],
                    "funcionario_id": r["funcionario_id"],
                    "nome": r["nome"],
                    "justificativa_devolucao": r.get("justificativa_devolucao") or r.get("observacao")
                })

            # 3.1 Obrigatoriedade de Carga Horária Informada para envio da escala (inclusive para Supervisor de Posto)
            ch_informada_row = r.get("carga_horaria_informada")
            if ch_informada_row is None or float(ch_informada_row or 0) <= 0:
                pendencias_impeditivas.append({
                    "grade_id": r["grade_id"],
                    "funcionario_id": r["funcionario_id"],
                    "matricula": r["matricula"],
                    "nome": r["nome"],
                    "cargo": r["cargo"],
                    "tipo": "CARGA_HORARIA_NAO_INFORMADA",
                    "motivo": "Carga Horária mensal não informada no cadastro da escala. Informe a Carga Horária antes de enviar.",
                    "detalhamento": f"Calculada: {r.get('total_horas_escaladas', 0)}h | Informada: Não preenchida"
                })
                continue

            # Verificar se há conflito de duplicidade no mesmo dia com outra unidade sinalizado na linha
            alertas_bloqueantes_row = []
            for alerta in (r.get("alertas_inconsistencias") or []):
                if alerta.get("codigo") in ("DUPLICIDADE_MESMO_DIA", "CODIGO_INCOMPATIVEL", "FERIAS_CONFLITO"):
                    alertas_bloqueantes_row.append({
                        "grade_id": r["grade_id"],
                        "funcionario_id": r["funcionario_id"],
                        "matricula": r["matricula"],
                        "nome": r["nome"],
                        "cargo": r["cargo"],
                        "tipo": alerta.get("codigo"),
                        "motivo": alerta.get("mensagem"),
                        "detalhamento": alerta.get("detalhe") or alerta.get("mensagem")
                    })
            if alertas_bloqueantes_row:
                pendencias_impeditivas.extend(alertas_bloqueantes_row)

            # 4. Colaboradores com divergência de carga horária (todas + bloqueantes)
            # Para Supervisor de Posto (modo_posto_informativo), divergências de carga horária e escalas
            # sem preenchimento são apenas informativas (não impeditivas), pois o colaborador pode completar
            # sua jornada em outros postos da unidade, cabendo a conferência consolidada à Chefia da Unidade.
            detalhamento_ch = r.get("detalhamento_carga_horaria") or (
                f"Calculada: {r.get('total_horas_escaladas', 0)}h | Informada: {r.get('carga_horaria_informada') or r.get('carga_horaria_mensal_teto', 0)}h"
            )
            if r.get("ultrapassou_carga_horaria"):
                motivo_exc = (
                    f"Informativo: carga calculada acima da informada ({r.get('total_horas_escaladas', 0)}h / {r.get('carga_horaria_mensal_teto', 0)}h — conferência final pela Chefia da Unidade)"
                    if modo_posto_informativo
                    else f"Excedente de +{r.get('horas_excedentes', 0)}h acima da carga horária informada ({r.get('total_horas_escaladas', 0)}h / {r.get('carga_horaria_mensal_teto', 0)}h)"
                )
                item_div = {
                    "grade_id": r["grade_id"],
                    "funcionario_id": r["funcionario_id"],
                    "matricula": r["matricula"],
                    "nome": r["nome"],
                    "cargo": r["cargo"],
                    "tipo": "EXCEDENTE",
                    "horas_planejadas": r.get("total_horas_escaladas", 0),
                    "horas_contratuais": r.get("carga_horaria_mensal_teto", 0),
                    "carga_horaria_semanal": r.get("carga_horaria_semanal", 40),
                    "diferenca_horas": r.get("horas_excedentes", 0),
                    "tem_justificativa": bool(r.get("tem_justificativa")),
                    "observacao": r.get("observacao"),
                    "detalhamento": detalhamento_ch,
                    "impeditiva": not modo_posto_informativo,
                    "motivo": motivo_exc
                }
                todas_divergencias_ch.append(item_div)
                if modo_posto_informativo:
                    prontas_envio.append({
                        "grade_id": r["grade_id"],
                        "funcionario_id": r["funcionario_id"],
                        "matricula": r["matricula"],
                        "nome": r["nome"],
                        "cargo": r["cargo"],
                        "status": status,
                        "enviado_por": r.get("enviado_por"),
                        "data_envio": r.get("data_envio"),
                        "revisado_por": r.get("revisado_por"),
                        "data_revisao": r.get("data_revisao"),
                        "aprovado_por": r.get("aprovado_por"),
                        "data_aprovacao": r.get("data_aprovacao")
                    })
                else:
                    divergentes_ch.append(item_div)
                    pendencias_impeditivas.append({
                        "grade_id": r["grade_id"],
                        "funcionario_id": r["funcionario_id"],
                        "matricula": r["matricula"],
                        "nome": r["nome"],
                        "cargo": r["cargo"],
                        "tipo": "CARGA_HORARIA_EXCEDIDA",
                        "motivo": item_div["motivo"],
                        "detalhamento": detalhamento_ch
                    })
            elif r.get("incompleta_carga_horaria"):
                tem_just = bool(r.get("tem_justificativa"))
                if modo_posto_informativo:
                    motivo_def = f"Informativo: carga parcial no posto ({r.get('total_horas_escaladas', 0)}h / {r.get('carga_horaria_mensal_teto', 0)}h — o restante pode ser cumprido em outros postos)"
                else:
                    motivo_def = (
                        f"Déficit de -{r.get('saldo_horas', 0)}h justificado nas observações ({r.get('observacao')})"
                        if tem_just
                        else f"Déficit de -{r.get('saldo_horas', 0)}h sem justificativa nas observações"
                    )
                item_div = {
                    "grade_id": r["grade_id"],
                    "funcionario_id": r["funcionario_id"],
                    "matricula": r["matricula"],
                    "nome": r["nome"],
                    "cargo": r["cargo"],
                    "tipo": "DEFICIT",
                    "horas_planejadas": r.get("total_horas_escaladas", 0),
                    "horas_contratuais": r.get("carga_horaria_mensal_teto", 0),
                    "carga_horaria_semanal": r.get("carga_horaria_semanal", 40),
                    "diferenca_horas": -abs(r.get("saldo_horas", 0)),
                    "tem_justificativa": tem_just,
                    "observacao": r.get("observacao"),
                    "detalhamento": detalhamento_ch,
                    "impeditiva": (not tem_just) and (not modo_posto_informativo),
                    "motivo": motivo_def
                }
                todas_divergencias_ch.append(item_div)
                if modo_posto_informativo:
                    prontas_envio.append({
                        "grade_id": r["grade_id"],
                        "funcionario_id": r["funcionario_id"],
                        "matricula": r["matricula"],
                        "nome": r["nome"],
                        "cargo": r["cargo"],
                        "status": status,
                        "enviado_por": r.get("enviado_por"),
                        "data_envio": r.get("data_envio"),
                        "revisado_por": r.get("revisado_por"),
                        "data_revisao": r.get("data_revisao"),
                        "aprovado_por": r.get("aprovado_por"),
                        "data_aprovacao": r.get("data_aprovacao")
                    })
                elif not tem_just:
                    divergentes_ch.append(item_div)
                    pendencias_impeditivas.append({
                        "grade_id": r["grade_id"],
                        "funcionario_id": r["funcionario_id"],
                        "matricula": r["matricula"],
                        "nome": r["nome"],
                        "cargo": r["cargo"],
                        "tipo": "DIVERGENCIA_CH_SEM_JUSTIFICATIVA",
                        "motivo": motivo_def,
                        "detalhamento": detalhamento_ch
                    })
                elif not alertas_bloqueantes_row:
                    prontas_envio.append({
                        "grade_id": r["grade_id"],
                        "funcionario_id": r["funcionario_id"],
                        "matricula": r["matricula"],
                        "nome": r["nome"],
                        "cargo": r["cargo"],
                        "status": status,
                        "enviado_por": r.get("enviado_por"),
                        "data_envio": r.get("data_envio"),
                        "revisado_por": r.get("revisado_por"),
                        "data_revisao": r.get("data_revisao"),
                        "aprovado_por": r.get("aprovado_por"),
                        "data_aprovacao": r.get("data_aprovacao")
                    })
            elif modo_posto_informativo or not alertas_bloqueantes_row:
                prontas_envio.append({
                    "grade_id": r["grade_id"],
                    "funcionario_id": r["funcionario_id"],
                    "matricula": r["matricula"],
                    "nome": r["nome"],
                    "cargo": r["cargo"],
                    "status": status,
                    "enviado_por": r.get("enviado_por"),
                    "data_envio": r.get("data_envio"),
                    "revisado_por": r.get("revisado_por"),
                    "data_revisao": r.get("data_revisao"),
                    "aprovado_por": r.get("aprovado_por"),
                    "data_aprovacao": r.get("data_aprovacao")
                })

        if modo_posto_informativo:
            pendencias_impeditivas = [
                p for p in pendencias_impeditivas
                if p.get("tipo") == "CARGA_HORARIA_NAO_INFORMADA"
            ]

        prontas_envio_divgp = [
            p for p in prontas_envio
            if p.get("status") not in ("Aguardando_DIVGP", "Em_Analise_DIVGP", "Aprovada", "Publicada")
        ]
        ja_na_divgp = [
            p for p in prontas_envio
            if p.get("status") in ("Aguardando_DIVGP", "Em_Analise_DIVGP", "Aprovada")
        ]

        lote_completo = (total_colaboradores > 0) and (len(sem_escala) == 0) and (len(pendencias_impeditivas) == 0)
        possui_impedimento_bloqueante = (
            len(pendencias_impeditivas) > 0
            if modo_posto_informativo
            else ((len(pendencias_impeditivas) > 0) or (len(prontas_envio) == 0 and len(publicadas) < total_colaboradores))
        )
        possui_alerta_incompleto = (len(sem_escala) > 0) or (len(escalas_incompletas) > 0)

        return {
            "unidade_id": unidade_id,
            "unidade_tem_postos_servico": unidade_tem_postos_servico,
            "modo_posto_informativo": modo_posto_informativo,
            "mes": mes,
            "ano": ano,
            "total_colaboradores": total_colaboradores,
            "total_escalas_preenchidas": total_escalas_preenchidas,
            "total_escalas_pendentes": len(sem_escala),
            "total_colaboradores_ferias": len(colaboradores_ferias),
            "total_divergentes_ch": len(divergentes_ch),
            "total_todas_divergencias_ch": len(todas_divergencias_ch),
            "total_pendencias_revisao": len(pendencias_revisao),
            "total_pendencias_impeditivas": len(pendencias_impeditivas),
            "total_escalas_incompletas": len(escalas_incompletas),
            "total_prontas_envio": len(prontas_envio),
            "total_prontas_envio_divgp": len(prontas_envio_divgp),
            "total_ja_na_divgp": len(ja_na_divgp),
            "total_publicadas": len(publicadas),
            "total_sem_escala": len(sem_escala),
            "total_devolvidas": len(devolvidas),
            "lote_completo": lote_completo,
            "possui_impedimento_bloqueante": possui_impedimento_bloqueante,
            "possui_alerta_incompleto": possui_alerta_incompleto,
            "sem_escala": sem_escala,
            "divergentes_ch": divergentes_ch,
            "todas_divergencias_ch": todas_divergencias_ch,
            "colaboradores_ferias": colaboradores_ferias,
            "pendencias_revisao": pendencias_revisao,
            "pendencias_impeditivas": pendencias_impeditivas,
            "escalas_incompletas": escalas_incompletas,
            "devolvidas": devolvidas,
            "prontas_envio": prontas_envio,
            "prontas_envio_divgp": prontas_envio_divgp
        }

    @staticmethod
    async def get_historico_grade(session: AsyncSession, id: int) -> List[Dict[str, Any]]:
        grade = await GradeProvider.get_by_id(session, id)
        if not grade:
            raise HTTPException(status_code=404, detail="Grade não encontrada.")
        return await GradeProvider.get_historico_grade(session, id)

    @staticmethod
    async def get_historico_lote_unidade(
        session: AsyncSession,
        unidade_id: int,
        mes: int,
        ano: int
    ) -> List[Dict[str, Any]]:
        if mes < 1 or mes > 12 or ano < 2000 or ano > 2100:
            raise HTTPException(status_code=400, detail="Mês ou ano inválido.")
        return await GradeProvider.get_historico_lote_unidade(session, unidade_id, mes, ano)

    @staticmethod
    async def enviar_superior(
        session: AsyncSession,
        id: int,
        username: str,
        observacao: Optional[str] = None,
        user_groups: Optional[List[str]] = None,
        is_admin: bool = False
    ):
        """
        Libera/encaminha a escala individual para o superior imediato (UORG Pai).
        """
        grade = await GradeProvider.get_by_id(session, id)
        if not grade:
            raise HTTPException(status_code=404, detail="Grade não encontrada.")

        scope = await GradeController._validar_escopo_usuario(
            session=session,
            username=username,
            user_groups=user_groups,
            is_admin=is_admin,
            unidade_id=grade.uorg_id,
            posto_id=grade.posto_id,
            acao="encaminhar escalas para revisão"
        )

        GradeController._garantir_permissao_status_divgp(
            grade, is_admin, "encaminhar ou alterar o status desta escala"
        )
        if not scope.get("is_admin") and scope.get("nivel") == "POSTO":
            raise HTTPException(
                status_code=403,
                detail="O perfil de Posto de Serviço só pode encaminhar escalas por meio do envio em lote ('Enviar Lote p/ Revisão') para o Chefe de Unidade."
            )

        GradeController._exigir_carga_horaria_informada(grade)
        status_ant = grade.status
        obs_efetiva = observacao if (observacao and observacao.strip()) else grade.observacao
        # Para Supervisor de Posto, carga horária incompleta é apenas informativa (pode ser completada em outros postos)
        is_supervisor_posto = (not scope.get("is_admin") and scope.get("nivel") == "POSTO")
        if not is_supervisor_posto:
            dias_dict = [{"dia": d.dia, "legenda_sigla": d.legenda_sigla} for d in grade.dias]
            await GradeController._validar_carga_horaria(
                session=session,
                funcionario_id=grade.funcionario_id,
                unidade_id=grade.uorg_id,
                mes=grade.mes,
                ano=grade.ano,
                dias=dias_dict,
                permitir_excedente=False,
                exigir_carga_completa_ou_justificativa=True,
                observacao=obs_efetiva,
                posto_id=grade.posto_id,
                grade_id_atual=grade.id,
                carga_horaria_informada=grade.carga_horaria_informada
            )

        atualizada = await GradeProvider.enviar_superior(session, id, username, observacao)
        await registrar_log(
            session=session,
            usuario=username,
            tela="Gestão de Escalas",
            tabela="grades",
            operacao="ENVIO_REVISAO",
            registro_id=id,
            dados_anteriores={"status": status_ant},
            dados_posteriores={
                "status": "Enviada_Superior",
                "enviado_por": username,
                "data_envio": atualizada.data_envio.isoformat() if (atualizada and atualizada.data_envio) else None,
                "observacao": obs_efetiva
            }
        )
        await session.commit()
        return atualizada

    @staticmethod
    async def enviar_lote_superior(
        session: AsyncSession,
        unidade_id: Optional[int],
        mes: int,
        ano: int,
        username: str,
        forcar_envio_incompleto: bool = False,
        justificativa_lote: Optional[str] = None,
        apenas_corretas: bool = False,
        user_groups: Optional[List[str]] = None,
        is_admin: bool = False,
        posto_id: Optional[int] = None,
        cargo_id: Optional[int] = None,
        status_filter: Optional[str] = None,
        apenas_publicadas: bool = False,
        search_term: Optional[str] = None,
        incluir_subordinadas: bool = False
    ):
        """
        Libera/encaminha em lote as escalas correspondentes aos filtros ativos da tela
        para a chefia superior imediata (Aguardando revisão).
        """
        scope = await GradeController._validar_escopo_usuario(
            session=session,
            username=username,
            user_groups=user_groups,
            is_admin=is_admin,
            unidade_id=unidade_id,
            posto_id=posto_id,
            acao="encaminhar lotes para revisão"
        )
        posto_ids_filtro: Optional[List[int]] = None
        if posto_id is not None:
            posto_ids_filtro = [int(posto_id)]
        elif not scope.get("is_admin") and scope.get("nivel") == "POSTO":
            posto_ids_filtro = [int(pid) for pid in (scope.get("posto_ids") or [])]

        resumo = await GradeController.get_resumo_lote(
            session, unidade_id, mes, ano,
            username=username, user_groups=user_groups, is_admin=is_admin,
            posto_id=posto_id,
            cargo_id=cargo_id,
            status_filter=status_filter,
            apenas_publicadas=apenas_publicadas,
            search_term=search_term,
            incluir_subordinadas=incluir_subordinadas
        )

        if resumo["total_colaboradores"] == 0:
            raise HTTPException(
                status_code=400,
                detail="Nenhum colaborador encontrado para os filtros selecionados."
            )

        elegiveis = resumo.get("prontas_envio_divgp") or resumo["prontas_envio"]
        grade_ids_filtro: Optional[List[int]] = None
        modo_posto_informativo = bool(resumo.get("modo_posto_informativo"))
        if modo_posto_informativo:
            elegiveis = [
                p for p in elegiveis
                if (p.get("status") or "").strip() in GradeController.STATUS_EDITAVEL_POSTO
            ]
        sem_ch_informada_list = [
            p for p in (resumo.get("pendencias_impeditivas") or [])
            if p.get("tipo") == "CARGA_HORARIA_NAO_INFORMADA"
        ]

        if apenas_corretas:
            if not elegiveis:
                raise HTTPException(
                    status_code=400,
                    detail="Não há escalas corretas/válidas (com Carga Horária informada) prontas para envio com os filtros selecionados."
                )
            grade_ids_filtro = [p["grade_id"] for p in elegiveis if p.get("grade_id")]
        elif modo_posto_informativo:
            if sem_ch_informada_list:
                nomes = [p["nome"] for p in sem_ch_informada_list]
                lista_str = "; ".join(nomes[:5])
                mais_str = f" e mais {len(nomes) - 5} colaborador(es)" if len(nomes) > 5 else ""
                raise HTTPException(
                    status_code=400,
                    detail=(
                        f"Envio impedido: existem {len(nomes)} escala(s) sem Carga Horária informada ({lista_str}{mais_str}). "
                        f"Informe a Carga Horária mensal em cada escala antes de enviar ou selecione a opção de enviar somente as escalas corretas."
                    )
                )
            if not elegiveis:
                raise HTTPException(
                    status_code=400,
                    detail="Não há escalas preenchidas prontas para envio à chefia da unidade com os filtros selecionados."
                )
            grade_ids_filtro = [p["grade_id"] for p in elegiveis if p.get("grade_id")]
        else:
            if sem_ch_informada_list:
                nomes = [p["nome"] for p in sem_ch_informada_list]
                lista_str = "; ".join(nomes[:5])
                mais_str = f" e mais {len(nomes) - 5} colaborador(es)" if len(nomes) > 5 else ""
                raise HTTPException(
                    status_code=400,
                    detail=(
                        f"Envio do lote impedido: existem {len(nomes)} escala(s) sem Carga Horária informada ({lista_str}{mais_str}). "
                        f"Informe a Carga Horária mensal em cada escala antes de enviar ou marque a opção de enviar somente as escalas corretas."
                    )
                )
            if resumo["total_divergentes_ch"] > 0:
                divergentes = [f"{d['nome']} ({d['motivo']})" for d in resumo["divergentes_ch"]]
                lista_str = "; ".join(divergentes[:5])
                mais_str = f" e mais {len(divergentes) - 5} colaborador(es)" if len(divergentes) > 5 else ""
                raise HTTPException(
                    status_code=400,
                    detail=(
                        f"Envio do lote impedido: existem {len(divergentes)} escala(s) com divergência de carga horária não justificada: "
                        f"{lista_str}{mais_str}. Corrija os turnos, informe uma justificativa nas observações ou marque a opção de enviar somente as escalas corretas."
                    )
                )

            if resumo["total_sem_escala"] > 0 and not forcar_envio_incompleto:
                faltantes = [f"{s['nome']} ({s['motivo']})" for s in resumo["sem_escala"]]
                lista_str = "; ".join(faltantes[:5])
                mais_str = f" e mais {len(faltantes) - 5} colaborador(es)" if len(faltantes) > 5 else ""
                raise HTTPException(
                    status_code=400,
                    detail=(
                        f"Envio de lote incompleto: existem {len(faltantes)} colaborador(es) no filtro atual sem escala preenchida ({lista_str}{mais_str}). "
                        f"Preencha todas as escalas, confirme o envio parcial justificado ou envie somente as escalas corretas."
                    )
                )

            if resumo["total_prontas_envio"] == 0:
                raise HTTPException(
                    status_code=400,
                    detail="Não há escalas pendentes prontas para envio com os filtros selecionados."
                )

            grade_ids_filtro = [p["grade_id"] for p in elegiveis if p.get("grade_id")]

        agora = datetime.now()
        justif_efetiva = justificativa_lote or (
            "Envio parcial em lote (somente escalas corretas) para revisão da chefia"
            if apenas_corretas else None
        )
        total = await GradeProvider.enviar_lote_superior(
            session, unidade_id, mes, ano, username,
            justificativa_lote=justif_efetiva,
            posto_ids=posto_ids_filtro,
            grade_ids=grade_ids_filtro
        )
        if total == 0:
            raise HTTPException(
                status_code=400,
                detail="Não há novas escalas pendentes prontas para envio com os filtros selecionados."
            )

        ids_impeditivos = {p["funcionario_id"] for p in resumo["pendencias_impeditivas"]}
        total_ignoradas = resumo["total_sem_escala"] + len(ids_impeditivos)
        await registrar_log(
            session=session,
            usuario=username,
            tela="Gestão de Escalas",
            tabela="grades_lote",
            operacao="ENVIO_LOTE_REVISAO",
            registro_id=f"{unidade_id or 'MULTI'}:{mes}:{ano}",
            dados_anteriores={"total_prontas": resumo["total_prontas_envio"], "total_sem_escala": resumo["total_sem_escala"]},
            dados_posteriores={
                "status_lote": "Enviada_Superior",
                "total_enviadas": total,
                "apenas_corretas": apenas_corretas,
                "total_ignoradas": total_ignoradas if apenas_corretas else 0,
                "enviado_por": username,
                "data_envio": agora.isoformat(),
                "lote_completo": resumo["lote_completo"],
                "justificativa_lote": justif_efetiva,
                "filtros": {
                    "unidade_id": unidade_id,
                    "posto_id": posto_id,
                    "cargo_id": cargo_id,
                    "status": status_filter,
                    "search": search_term,
                    "incluir_subordinadas": incluir_subordinadas
                }
            }
        )
        await session.commit()
        if apenas_corretas:
            qtd_colabs = len(grade_ids_filtro or [])
            msg = (
                f"Envio seletivo (somente corretas): {total} escala(s) "
                f"enviada(s) para revisão da chefia por {username} em {agora.strftime('%d/%m/%Y %H:%M')}."
            )
            if total_ignoradas > 0:
                msg += f" {total_ignoradas} colaborador(es) com pendências ou sem escala permaneceram para ajuste."
        else:
            msg = f"Lote de {total} escala(s) enviado para revisão da chefia por {username} em {agora.strftime('%d/%m/%Y %H:%M')}."
        return {
            "message": msg,
            "total": total,
            "apenas_corretas": apenas_corretas,
            "total_ignoradas": total_ignoradas if apenas_corretas else 0,
            "enviado_por": username,
            "data_envio": agora.isoformat(),
            "lote_completo": resumo["lote_completo"],
            "total_sem_escala": resumo["total_sem_escala"]
        }

    @staticmethod
    async def iniciar_revisao(session: AsyncSession, id: int, username: str, observacao: Optional[str] = None, user_groups: List[str] = None, is_admin: bool = False):
        """
        Chefia da unidade inicia a revisão da escala ('Em_Revisao' — Em revisão).
        """
        grade = await GradeProvider.get_by_id(session, id)
        if not grade:
            raise HTTPException(status_code=404, detail="Grade não encontrada.")
        GradeController._garantir_permissao_status_divgp(
            grade, is_admin, "iniciar revisão ou alterar o status desta escala"
        )
        is_top = await GerenciaProvider.is_top_level_manager(session, username, grade.uorg_id, user_groups)
        if not is_top and not is_admin:
            raise HTTPException(
                status_code=403,
                detail="Apenas a chefia da unidade ou a DIVGP pode iniciar a revisão da escala."
            )
        status_ant = grade.status
        atualizada = await GradeProvider.iniciar_revisao(session, id, username, observacao)
        await registrar_log(
            session=session,
            usuario=username,
            tela="Gestão de Escalas",
            tabela="grades",
            operacao="INICIO_REVISAO",
            registro_id=id,
            dados_anteriores={"status": status_ant},
            dados_posteriores={
                "status": "Em_Revisao",
                "revisado_por": username,
                "data_revisao": atualizada.data_revisao.isoformat() if (atualizada and atualizada.data_revisao) else None
            }
        )
        await session.commit()
        return atualizada

    @staticmethod
    async def enviar_divgp(session: AsyncSession, id: int, username: str, observacao: Optional[str] = None, user_groups: List[str] = None, is_admin: bool = False):
        """
        Chefia da unidade encaminha a escala revisada para a DIVGP ('Aguardando_DIVGP' — Aguardando DIVGP).
        """
        grade = await GradeProvider.get_by_id(session, id)
        if not grade:
            raise HTTPException(status_code=404, detail="Grade não encontrada.")
        GradeController._garantir_permissao_status_divgp(
            grade, is_admin, "encaminhar ou alterar o status desta escala"
        )
        if not scope.get("is_admin") and scope.get("nivel") == "POSTO":
            raise HTTPException(
                status_code=403,
                detail="O perfil de Posto de Serviço só pode encaminhar escalas por meio do envio em lote ('Enviar Lote p/ Revisão') para o Chefe de Unidade."
            )

        is_top = await GerenciaProvider.is_top_level_manager(session, username, grade.uorg_id, user_groups)
        if not is_top and not is_admin:
            raise HTTPException(
                status_code=403,
                detail="Apenas a chefia da unidade (ou a DIVGP) pode encaminhar a escala para a DIVGP."
            )

        GradeController._exigir_carga_horaria_informada(grade)
        status_ant = grade.status
        obs_efetiva = observacao if (observacao and observacao.strip()) else grade.observacao
        dias_dict = [{"dia": d.dia, "legenda_sigla": d.legenda_sigla} for d in grade.dias]
        await GradeController._validar_carga_horaria(
            session=session,
            funcionario_id=grade.funcionario_id,
            unidade_id=grade.uorg_id,
            mes=grade.mes,
            ano=grade.ano,
            dias=dias_dict,
            permitir_excedente=is_admin,
            exigir_carga_completa_ou_justificativa=True,
            observacao=obs_efetiva,
            posto_id=grade.posto_id,
            grade_id_atual=grade.id,
            carga_horaria_informada=grade.carga_horaria_informada
        )
        atualizada = await GradeProvider.enviar_divgp(session, id, username, observacao)
        await registrar_log(
            session=session,
            usuario=username,
            tela="Gestão de Escalas",
            tabela="grades",
            operacao="ENVIO_DIVGP",
            registro_id=id,
            dados_anteriores={"status": status_ant},
            dados_posteriores={
                "status": "Aguardando_DIVGP",
                "revisado_por": username,
                "data_revisao": atualizada.data_revisao.isoformat() if (atualizada and atualizada.data_revisao) else None
            }
        )
        await session.commit()
        return atualizada

    @staticmethod
    async def enviar_lote_divgp(
        session: AsyncSession,
        unidade_id: Optional[int],
        mes: int,
        ano: int,
        username: str,
        user_groups: List[str] = None,
        is_admin: bool = False,
        forcar_envio_incompleto: bool = False,
        justificativa_lote: Optional[str] = None,
        apenas_corretas: bool = False,
        posto_id: Optional[int] = None,
        cargo_id: Optional[int] = None,
        status_filter: Optional[str] = None,
        apenas_publicadas: bool = False,
        search_term: Optional[str] = None,
        incluir_subordinadas: bool = False
    ):
        """
        Chefia da unidade (ou DIVGP) encaminha em lote as escalas correspondentes aos filtros ativos
        para a DIVGP ('Aguardando_DIVGP' — Aguardando DIVGP).
        """
        if unidade_id is not None:
            is_top = await GerenciaProvider.is_top_level_manager(session, username, unidade_id, user_groups)
            if not is_top and not is_admin:
                raise HTTPException(
                    status_code=403,
                    detail="Apenas a chefia da unidade (ou a DIVGP) pode encaminhar o lote de escalas para a DIVGP."
                )
        elif not is_admin:
            scope_check = await GerenciaProvider.get_user_scope(session, username, user_groups or [])
            if scope_check.get("nivel") not in ("UORG", "UNIDADE", "SETOR", "DIVGP_ADMIN") and not scope_check.get("is_admin"):
                raise HTTPException(
                    status_code=403,
                    detail="Apenas a chefia da unidade (ou a DIVGP) pode encaminhar o lote de escalas para a DIVGP."
                )

        resumo = await GradeController.get_resumo_lote(
            session, unidade_id, mes, ano,
            username=username, user_groups=user_groups, is_admin=is_admin,
            posto_id=posto_id,
            cargo_id=cargo_id,
            status_filter=status_filter,
            apenas_publicadas=apenas_publicadas,
            search_term=search_term,
            incluir_subordinadas=incluir_subordinadas
        )

        if resumo["total_colaboradores"] == 0:
            raise HTTPException(
                status_code=400,
                detail="Nenhum colaborador encontrado para os filtros selecionados."
            )

        elegiveis_divgp = resumo.get("prontas_envio_divgp") or [
            p for p in resumo["prontas_envio"]
            if p.get("status") not in ("Aguardando_DIVGP", "Em_Analise_DIVGP", "Aprovada", "Publicada")
        ]
        grade_ids_filtro: Optional[List[int]] = None

        if apenas_corretas:
            if not elegiveis_divgp:
                raise HTTPException(
                    status_code=400,
                    detail="Não há novas escalas corretas/válidas prontas para encaminhamento à DIVGP com os filtros selecionados."
                )
            grade_ids_filtro = [p["grade_id"] for p in elegiveis_divgp if p.get("grade_id")]
        else:
            sem_ch_informada_list = [
                p for p in (resumo.get("pendencias_impeditivas") or [])
                if p.get("tipo") == "CARGA_HORARIA_NAO_INFORMADA"
            ]
            if sem_ch_informada_list:
                nomes = [p["nome"] for p in sem_ch_informada_list]
                lista_str = "; ".join(nomes[:5])
                mais_str = f" e mais {len(nomes) - 5} colaborador(es)" if len(nomes) > 5 else ""
                raise HTTPException(
                    status_code=400,
                    detail=(
                        f"Não foi possível encaminhar o lote para a DIVGP pois existem {len(nomes)} escala(s) sem Carga Horária informada ({lista_str}{mais_str}). "
                        f"Informe a Carga Horária mensal em cada escala antes de enviar ou selecione a opção de enviar somente as escalas corretas."
                    )
                )

            divergentes = []
            for d in resumo["divergentes_ch"]:
                if "Excedente" in d["motivo"] and is_admin:
                    continue
                divergentes.append(f"{d['nome']} ({d['motivo']})")

            if divergentes:
                lista_str = "; ".join(divergentes[:5])
                mais_str = f" e mais {len(divergentes) - 5} colaborador(es)" if len(divergentes) > 5 else ""
                raise HTTPException(
                    status_code=400,
                    detail=(
                        f"Não foi possível encaminhar o lote para a DIVGP pois existem {len(divergentes)} escala(s) com divergência de carga horária não justificada: "
                        f"{lista_str}{mais_str}. Corrija os turnos, informe uma justificativa nas observações ou selecione a opção de enviar somente as escalas corretas."
                    )
                )

            if resumo["total_sem_escala"] > 0 and not forcar_envio_incompleto:
                faltantes = [f"{s['nome']} ({s['motivo']})" for s in resumo["sem_escala"]]
                lista_str = "; ".join(faltantes[:5])
                mais_str = f" e mais {len(faltantes) - 5} colaborador(es)" if len(faltantes) > 5 else ""
                raise HTTPException(
                    status_code=400,
                    detail=(
                        f"Envio de lote incompleto para a DIVGP: existem {len(faltantes)} colaborador(es) no filtro atual sem escala preenchida ({lista_str}{mais_str}). "
                        f"Complete todas as escalas, confirme o envio parcial justificado ou envie somente as escalas corretas."
                    )
                )

            if resumo["total_prontas_envio"] == 0 and not (is_admin and len(resumo["divergentes_ch"]) > 0):
                raise HTTPException(
                    status_code=400,
                    detail="Não há escalas pendentes prontas para encaminhamento à DIVGP com os filtros selecionados."
                )

            ids_validos = {p["grade_id"] for p in elegiveis_divgp if p.get("grade_id")}
            if is_admin:
                for d in resumo["divergentes_ch"]:
                    if "Excedente" in d["motivo"] and d.get("grade_id"):
                        ids_validos.add(d["grade_id"])
            grade_ids_filtro = list(ids_validos)

        agora = datetime.now()
        justif_efetiva = justificativa_lote or (
            "Envio seletivo à DIVGP (somente escalas corretas/válidas)"
            if apenas_corretas else None
        )
        total = await GradeProvider.enviar_lote_divgp(
            session, unidade_id, mes, ano, username,
            justificativa_lote=justif_efetiva,
            grade_ids=grade_ids_filtro
        )
        if total == 0:
            raise HTTPException(
                status_code=400,
                detail="Não há novas escalas pendentes prontas para encaminhamento à DIVGP com os filtros selecionados (as escalas corretas já podem ter sido encaminhadas)."
            )

        ids_impeditivos = {p["funcionario_id"] for p in resumo["pendencias_impeditivas"]}
        total_ignoradas = resumo["total_sem_escala"] + len(ids_impeditivos)
        await registrar_log(
            session=session,
            usuario=username,
            tela="Gestão de Escalas",
            tabela="grades_lote",
            operacao="ENVIO_LOTE_DIVGP",
            registro_id=f"{unidade_id or 'MULTI'}:{mes}:{ano}",
            dados_anteriores={
                "total_prontas": resumo["total_prontas_envio"],
                "total_prontas_divgp": len(elegiveis_divgp),
                "total_sem_escala": resumo["total_sem_escala"]
            },
            dados_posteriores={
                "status_lote": "Aguardando_DIVGP",
                "total_encaminhadas": total,
                "apenas_corretas": apenas_corretas,
                "total_ignoradas": total_ignoradas if apenas_corretas else 0,
                "revisado_por": username,
                "data_revisao": agora.isoformat(),
                "lote_completo": resumo["lote_completo"],
                "justificativa_lote": justif_efetiva,
                "filtros": {
                    "unidade_id": unidade_id,
                    "posto_id": posto_id,
                    "cargo_id": cargo_id,
                    "status": status_filter,
                    "search": search_term,
                    "incluir_subordinadas": incluir_subordinadas
                }
            }
        )
        await session.commit()
        if apenas_corretas:
            msg = (
                f"Envio seletivo à DIVGP (somente corretas): {total} escala(s) "
                f"encaminhada(s) por {username} em {agora.strftime('%d/%m/%Y %H:%M')}."
            )
            if total_ignoradas > 0:
                msg += f" {total_ignoradas} colaborador(es) com pendências ou sem escala permaneceram para ajuste."
        else:
            msg = f"Lote de {total} escala(s) revisado e encaminhado para a DIVGP por {username} em {agora.strftime('%d/%m/%Y %H:%M')}."
        return {
            "message": msg,
            "total": total,
            "apenas_corretas": apenas_corretas,
            "total_ignoradas": total_ignoradas if apenas_corretas else 0,
            "revisado_por": username,
            "data_revisao": agora.isoformat(),
            "lote_completo": resumo["lote_completo"],
            "total_sem_escala": resumo["total_sem_escala"]
        }

    @staticmethod
    async def iniciar_analise_divgp(session: AsyncSession, id: int, username: str, observacao: Optional[str] = None, is_admin: bool = False):
        """
        DIVGP inicia a análise da escala ('Em_Analise_DIVGP' — Em análise DIVGP).
        """
        if not is_admin:
            raise HTTPException(status_code=403, detail="Apenas usuários com perfil DIVGP podem colocar a escala em análise DIVGP.")
        grade = await GradeProvider.get_by_id(session, id)
        if not grade:
            raise HTTPException(status_code=404, detail="Grade não encontrada.")
        GradeController._garantir_nao_publicada(grade)
        if grade.status not in GradeController.STATUS_AVALIACAO_DIVGP:
            raise HTTPException(
                status_code=400,
                detail="Somente escalas encaminhadas para avaliação da DIVGP podem entrar em análise DIVGP."
            )
        status_ant = grade.status
        atualizada = await GradeProvider.iniciar_analise_divgp(session, id, username, observacao)
        await registrar_log(
            session=session,
            usuario=username,
            tela="Painel DIVGP",
            tabela="grades",
            operacao="INICIO_ANALISE_DIVGP",
            registro_id=id,
            dados_anteriores={"status": status_ant},
            dados_posteriores={"status": "Em_Analise_DIVGP", "analisado_por": username}
        )
        await session.commit()
        return atualizada

    @staticmethod
    async def aprovar_grade(session: AsyncSession, id: int, username: str, observacao: Optional[str] = None, is_admin: bool = False):
        """
        DIVGP aprova a escala para publicação ('Aprovada' — Aprovada para publicação).
        """
        if not is_admin:
            raise HTTPException(status_code=403, detail="Apenas usuários com perfil DIVGP podem aprovar a escala para publicação.")
        grade = await GradeProvider.get_by_id(session, id)
        if not grade:
            raise HTTPException(status_code=404, detail="Grade não encontrada.")
        GradeController._garantir_nao_publicada(grade)
        if grade.status not in GradeController.STATUS_AVALIACAO_DIVGP:
            raise HTTPException(
                status_code=400,
                detail="Somente escalas encaminhadas para avaliação da DIVGP podem ser aprovadas pela DIVGP."
            )

        GradeController._exigir_carga_horaria_informada(grade)
        status_ant = grade.status
        obs_efetiva = observacao if (observacao and observacao.strip()) else grade.observacao
        dias_dict = [{"dia": d.dia, "legenda_sigla": d.legenda_sigla} for d in grade.dias]
        await GradeController._validar_carga_horaria(
            session=session,
            funcionario_id=grade.funcionario_id,
            unidade_id=grade.uorg_id,
            mes=grade.mes,
            ano=grade.ano,
            dias=dias_dict,
            permitir_excedente=is_admin,
            exigir_carga_completa_ou_justificativa=True,
            observacao=obs_efetiva,
            posto_id=grade.posto_id,
            grade_id_atual=grade.id,
            carga_horaria_informada=grade.carga_horaria_informada
        )
        atualizada = await GradeProvider.aprovar_grade(session, id, username, observacao)
        await registrar_log(
            session=session,
            usuario=username,
            tela="Painel DIVGP",
            tabela="grades",
            operacao="APROVACAO",
            registro_id=id,
            dados_anteriores={"status": status_ant},
            dados_posteriores={
                "status": "Aprovada",
                "aprovado_por": username,
                "data_aprovacao": atualizada.data_aprovacao.isoformat() if (atualizada and atualizada.data_aprovacao) else None
            }
        )
        await session.commit()
        return atualizada

    @staticmethod
    async def devolver_grade(session: AsyncSession, id: int, username: str, motivo: Optional[str] = None, user_groups: List[str] = None, is_admin: bool = False):
        """
        Devolve a escala para o gestor subordinado realizar correções, exigindo e registrando a justificativa de devolução.
        """
        grade = await GradeProvider.get_by_id(session, id)
        if not grade:
            raise HTTPException(status_code=404, detail="Grade não encontrada.")

        GradeController._garantir_nao_publicada(grade)

        # Se já está em avaliação da DIVGP, SOMENTE a DIVGP pode devolver para o órgão de origem
        if grade.status in GradeController.STATUS_AVALIACAO_DIVGP:
            if not is_admin:
                raise HTTPException(
                    status_code=403,
                    detail="Esta escala já está em avaliação pela DIVGP. Somente a DIVGP pode devolvê-la para ajustes na unidade de origem."
                )
        else:
            # Fora da fila da DIVGP, apenas chefia superior ou DIVGP pode devolver
            is_top = await GerenciaProvider.is_top_level_manager(session, username, grade.uorg_id, user_groups)
            if not is_top and not is_admin:
                raise HTTPException(
                    status_code=403,
                    detail="Apenas o gestor de nível hierárquico superior ou a DIVGP pode devolver a escala para correções."
                )

        if not motivo or len(motivo.strip()) < 3:
            raise HTTPException(
                status_code=400,
                detail="É obrigatório informar a justificativa de devolução (mínimo de 3 caracteres) para devolver a escala para correção."
            )

        status_ant = grade.status
        motivo_limpo = motivo.strip()
        atualizada = await GradeProvider.devolver_grade(session, id, username, motivo_limpo)
        await registrar_log(
            session=session,
            usuario=username,
            tela="Gestão de Escalas",
            tabela="grades",
            operacao="DEVOLUCAO_CORRECAO",
            registro_id=id,
            dados_anteriores={"status": status_ant},
            dados_posteriores={
                "status": "Devolvida",
                "devolvido_por": username,
                "data_devolucao": atualizada.data_devolucao.isoformat() if (atualizada and atualizada.data_devolucao) else None,
                "justificativa_devolucao": motivo_limpo
            }
        )
        await session.commit()
        return atualizada

    @staticmethod
    async def publish_grade(session: AsyncSession, id: int, username: str, user_groups: List[str] = None, is_admin: bool = False):
        grade = await GradeProvider.get_by_id(session, id)
        if not grade:
            raise HTTPException(status_code=404, detail="Grade não encontrada.")

        GradeController._garantir_nao_publicada(grade)

        # Somente a DIVGP pode homologar e publicar escalas
        if not is_admin:
            raise HTTPException(
                status_code=403,
                detail="Somente a DIVGP pode homologar e publicar escalas."
            )
        
        GradeController._exigir_carga_horaria_informada(grade)
        status_ant = grade.status
        # Validar carga horária calculada x informada antes de publicar
        dias_dict = [{"dia": d.dia, "legenda_sigla": d.legenda_sigla} for d in grade.dias]
        await GradeController._validar_carga_horaria(
            session=session,
            funcionario_id=grade.funcionario_id,
            unidade_id=grade.uorg_id,
            mes=grade.mes,
            ano=grade.ano,
            dias=dias_dict,
            permitir_excedente=is_admin,
            exigir_carga_completa_ou_justificativa=True,
            observacao=grade.observacao,
            posto_id=grade.posto_id,
            grade_id_atual=grade.id,
            carga_horaria_informada=grade.carga_horaria_informada
        )

        atualizada = await GradeProvider.publish_grade(session, id, username)
        await registrar_log(
            session=session,
            usuario=username,
            tela="Painel DIVGP",
            tabela="grades",
            operacao="PUBLICACAO",
            registro_id=id,
            dados_anteriores={"status": status_ant},
            dados_posteriores={
                "status": "Publicada",
                "publicado_por": username,
                "data_publicacao": atualizada.data_publicacao.isoformat() if (atualizada and atualizada.data_publicacao) else None
            }
        )
        await session.commit()
        return atualizada

    @staticmethod
    async def get_versoes_publicadas_unidade(
        session: AsyncSession,
        unidade_id: int,
        mes: int,
        ano: int
    ) -> List[Dict[str, Any]]:
        if mes < 1 or mes > 12 or ano < 2000 or ano > 2100:
            raise HTTPException(status_code=400, detail="Mês ou ano inválido.")
        return await GradeProvider.get_versoes_publicadas_unidade(session, unidade_id, mes, ano)

    @staticmethod
    async def get_versao_publicada_by_id(
        session: AsyncSession,
        versao_id: int
    ) -> Dict[str, Any]:
        versao = await GradeProvider.get_versao_publicada_by_id(session, versao_id)
        if not versao:
            raise HTTPException(status_code=404, detail="Versão publicada não encontrada.")
        return versao

    @staticmethod
    async def get_opcoes_consulta_publica(session: AsyncSession) -> Dict[str, Any]:
        return await GradeProvider.get_opcoes_consulta_publica(session)

    @staticmethod
    async def get_consulta_publica_escalas(
        session: AsyncSession,
        mes: int,
        ano: int,
        unidade_id: Optional[int] = None,
        posto_id: Optional[int] = None,
        cargo_id: Optional[int] = None,
        search_term: Optional[str] = None,
        incluir_subordinadas: bool = True
    ) -> Dict[str, Any]:
        if mes < 1 or mes > 12:
            raise HTTPException(status_code=400, detail="Mês inválido. O mês deve estar entre 1 e 12.")
        if ano < 2000 or ano > 2100:
            raise HTTPException(status_code=400, detail="Ano inválido.")
        return await GradeProvider.get_consulta_publica_escalas(
            session=session,
            mes=mes,
            ano=ano,
            unidade_id=unidade_id,
            posto_id=posto_id,
            cargo_id=cargo_id,
            search_term=search_term,
            incluir_subordinadas=incluir_subordinadas
        )

    @staticmethod
    async def get_consulta_publica_historico(
        session: AsyncSession,
        unidade_id: Optional[int] = None,
        posto_id: Optional[int] = None,
        search_term: Optional[str] = None,
        ano: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        return await GradeProvider.get_consulta_publica_historico_colaborador_ou_unidade(
            session=session,
            unidade_id=unidade_id,
            posto_id=posto_id,
            search_term=search_term,
            ano=ano
        )

    @staticmethod
    async def get_historico_escalas_publicadas_unidades(
        session: AsyncSession,
        unidade_id: Optional[int] = None,
        mes: Optional[int] = None,
        ano: Optional[int] = None,
        search_unidade: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        return await GradeProvider.get_historico_escalas_publicadas_unidades(
            session=session,
            unidade_id=unidade_id,
            mes=mes,
            ano=ano,
            search_unidade=search_unidade
        )

    @staticmethod
    async def reabrir_unidade_para_correcao(
        session: AsyncSession,
        unidade_id: int,
        mes: int,
        ano: int,
        username: str,
        motivo: Optional[str] = None,
        is_admin: bool = False
    ) -> Dict[str, Any]:
        raise HTTPException(
            status_code=400,
            detail="Escalas publicadas são definitivas e não podem mais ter o status alterado ou ser reabertas."
        )

    @staticmethod
    async def publish_all_in_unit(
        session: AsyncSession,
        unidade_id: Optional[int],
        mes: int,
        ano: int,
        username: str,
        user_groups: List[str] = None,
        is_admin: bool = False,
        forcar_envio_incompleto: bool = False,
        justificativa_lote: Optional[str] = None,
        posto_id: Optional[int] = None,
        cargo_id: Optional[int] = None,
        status_filter: Optional[str] = None,
        apenas_publicadas: bool = False,
        search_term: Optional[str] = None,
        incluir_subordinadas: bool = False,
        somente_avaliacao_divgp: bool = False
    ):
        # Somente a DIVGP pode publicar lotes de escalas
        if not is_admin:
            raise HTTPException(
                status_code=403,
                detail="Somente a DIVGP pode publicar escalas."
            )

        resumo = await GradeController.get_resumo_lote(
            session, unidade_id, mes, ano,
            username=username, user_groups=user_groups, is_admin=is_admin,
            posto_id=posto_id,
            cargo_id=cargo_id,
            status_filter=status_filter,
            apenas_publicadas=apenas_publicadas,
            search_term=search_term,
            incluir_subordinadas=incluir_subordinadas
        )

        if resumo["total_colaboradores"] == 0:
            raise HTTPException(
                status_code=400,
                detail="Nenhum colaborador encontrado para os filtros selecionados."
            )

        sem_ch_informada_list = [
            p for p in (resumo.get("pendencias_impeditivas") or [])
            if p.get("tipo") == "CARGA_HORARIA_NAO_INFORMADA"
        ]
        if sem_ch_informada_list:
            nomes = [p["nome"] for p in sem_ch_informada_list]
            lista_str = "; ".join(nomes[:5])
            mais_str = f" e mais {len(nomes) - 5} colaborador(es)" if len(nomes) > 5 else ""
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Não foi possível publicar o lote pois existem {len(nomes)} escala(s) sem Carga Horária informada ({lista_str}{mais_str}). "
                    f"Informe a Carga Horária mensal em cada escala antes de publicar."
                )
            )

        divergentes = []
        for d in resumo["divergentes_ch"]:
            if "Excedente" in d["motivo"] and is_admin:
                continue
            divergentes.append(f"{d['nome']} ({d['motivo']})")

        if divergentes:
            lista_str = "; ".join(divergentes[:5])
            mais_str = f" e mais {len(divergentes) - 5} colaborador(es)" if len(divergentes) > 5 else ""
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Não foi possível publicar o lote pois existem {len(divergentes)} escala(s) com divergência de carga horária não justificada: "
                    f"{lista_str}{mais_str}. Corrija os turnos ou informe uma justificativa nas observações da escala."
                )
            )

        if resumo["total_sem_escala"] > 0 and not forcar_envio_incompleto:
            faltantes = [f"{s['nome']} ({s['motivo']})" for s in resumo["sem_escala"]]
            lista_str = "; ".join(faltantes[:5])
            mais_str = f" e mais {len(faltantes) - 5} colaborador(es)" if len(faltantes) > 5 else ""
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Publicação de lote incompleto: existem {len(faltantes)} colaborador(es) no filtro atual sem escala preenchida ({lista_str}{mais_str}). "
                    f"Complete todas as escalas ou confirme a publicação parcial justificada."
                )
            )

        ids_publicar = {
            p["grade_id"]
            for p in resumo["prontas_envio"]
            if p.get("grade_id")
            and p.get("status") != "Publicada"
            and (not somente_avaliacao_divgp or p.get("status") in GradeController.STATUS_AVALIACAO_DIVGP)
        }
        if is_admin:
            for d in resumo["divergentes_ch"]:
                if "Excedente" in d["motivo"] and d.get("grade_id"):
                    if not somente_avaliacao_divgp:
                        ids_publicar.add(d["grade_id"])

        if not ids_publicar:
            raise HTTPException(
                status_code=400,
                detail=(
                    "Não há escalas encaminhadas para aprovação da DIVGP prontas para publicação nesta unidade."
                    if somente_avaliacao_divgp
                    else "Não há escalas pendentes prontas para publicação com os filtros selecionados."
                )
            )

        pub_res = await GradeProvider.publish_all_in_unit(
            session, unidade_id, mes, ano, username,
            justificativa_lote=justificativa_lote,
            grade_ids=list(ids_publicar)
        )
        total = pub_res["total"]
        uorg_nome = pub_res["uorg_nome"]
        data_pub_iso = pub_res["data_publicacao"]
        agora_fmt = datetime.fromisoformat(data_pub_iso).strftime("%d/%m/%Y %H:%M")

        await registrar_log(
            session=session,
            usuario=username,
            tela="Painel DIVGP",
            tabela="grades_lote",
            operacao="PUBLICACAO_UNIDADE",
            registro_id=f"{unidade_id or 'MULTI'}:{mes}:{ano}",
            dados_anteriores={
                "total_prontas": resumo["total_prontas_envio"],
                "total_publicadas_antes": resumo["total_publicadas"]
            },
            dados_posteriores={
                "status_unidade": "Publicada",
                "uorg_id": unidade_id,
                "uorg_nome": uorg_nome,
                "total_publicadas": total,
                "publicado_por": username,
                "data_publicacao": data_pub_iso,
                "lote_completo": resumo["lote_completo"],
                "observacao": justificativa_lote,
                "filtros": {
                    "unidade_id": unidade_id,
                    "posto_id": posto_id,
                    "cargo_id": cargo_id,
                    "status": status_filter,
                    "search": search_term,
                    "incluir_subordinadas": incluir_subordinadas
                }
            }
        )
        await session.commit()

        return {
            "message": f"Lote publicado com sucesso ({uorg_nome}): {total} escala(s) disponibilizada(s) para consulta por {username} em {agora_fmt}.",
            "total": total,
            "versao": 0,
            "versao_id": None,
            "is_republicacao": False,
            "uorg_id": unidade_id,
            "uorg_nome": uorg_nome,
            "publicado_por": username,
            "data_publicacao": data_pub_iso,
            "lote_completo": resumo["lote_completo"]
        }

    @staticmethod
    async def get_indicators(
        session: AsyncSession,
        unidade_id: Optional[int],
        mes: int,
        ano: int,
        posto_id: Optional[int] = None,
        cargo_id: Optional[int] = None,
        search_term: Optional[str] = None,
        incluir_subordinadas: bool = True,
        username: Optional[str] = None,
        user_groups: Optional[List[str]] = None,
        is_admin: bool = False
    ) -> Dict[str, int]:
        if mes < 1 or mes > 12:
            raise HTTPException(status_code=400, detail="Mês inválido. O mês deve estar entre 1 e 12.")
        if ano < 2000 or ano > 2100:
            raise HTTPException(status_code=400, detail="Ano inválido.")

        scope = await GradeController._validar_escopo_usuario(
            session=session,
            username=username,
            user_groups=user_groups,
            is_admin=is_admin,
            unidade_id=unidade_id,
            posto_id=posto_id,
            acao="visualizar indicadores de escalas"
        )
        if not scope.get("is_admin"):
            allowed_uorgs_list = list(scope.get("uorg_ids") or [])
            if not allowed_uorgs_list:
                return {
                    "total_funcionarios": 0,
                    "escalas_preenchidas": 0,
                    "escalas_pendentes": 0,
                    "escalas_aprovadas": 0,
                    "escalas_publicadas": 0,
                    "total_inconsistencias": 0,
                }
            if unidade_id is None and len(allowed_uorgs_list) == 1:
                unidade_id = allowed_uorgs_list[0]
                incluir_subordinadas = False
            if scope.get("nivel") == "POSTO":
                allowed_postos_list = list(scope.get("posto_ids") or [])
                if posto_id is None and len(allowed_postos_list) == 1:
                    posto_id = allowed_postos_list[0]

        return await GradeProvider.get_indicators(
            session=session,
            unidade_id=unidade_id,
            mes=mes,
            ano=ano,
            posto_id=posto_id,
            cargo_id=cargo_id,
            search_term=search_term,
            incluir_subordinadas=incluir_subordinadas
        )

    @staticmethod
    async def get_by_id(session: AsyncSession, id: int):
        grade = await GradeProvider.get_by_id(session, id)
        if not grade:
            raise HTTPException(status_code=404, detail="Grade não encontrada.")
        return grade

    @staticmethod
    async def create(
        session: AsyncSession,
        data: dict,
        username: str,
        is_admin: bool = False,
        user_groups: Optional[List[str]] = None
    ):
        funcionario_id = data.get("funcionario_id")
        unidade_id = data.get("unidade_id")
        posto_id = data.get("posto_id")
        mes = data.get("mes")
        ano = data.get("ano")
        permitir_excedente = data.pop("permitir_excedente", False)

        if not funcionario_id or not unidade_id or not mes or not ano:
            raise HTTPException(
                status_code=400, 
                detail="Colaborador, Unidade, Mês e Ano são obrigatórios."
            )

        ch_informada = data.get("carga_horaria_informada")
        if ch_informada is None or str(ch_informada).strip() == "":
            raise HTTPException(
                status_code=400,
                detail="A Carga Horária mensal deve ser informada ao cadastrar a escala do colaborador."
            )
        try:
            ch_informada_val = round(float(ch_informada), 1)
        except (TypeError, ValueError):
            raise HTTPException(
                status_code=400,
                detail="Informe um valor numérico válido para a Carga Horária mensal."
            )
        if ch_informada_val <= 0:
            raise HTTPException(
                status_code=400,
                detail="A Carga Horária mensal informada deve ser maior que zero."
            )
        data["carga_horaria_informada"] = ch_informada_val

        scope = await GradeController._validar_escopo_usuario(
            session=session,
            username=username,
            user_groups=user_groups,
            is_admin=is_admin,
            unidade_id=int(unidade_id),
            posto_id=int(posto_id) if posto_id else None,
            acao="lançar escalas"
        )

        # Se posto_id não veio no payload, resolver automaticamente pela lotação ativa do colaborador naquela unidade
        if not posto_id:
            func_obj = await FuncionarioProvider.get_by_id(session, int(funcionario_id))
            if func_obj and getattr(func_obj, "lotacoes", None):
                _, last_d = calendar.monthrange(int(ano), int(mes))
                m_ini = date(int(ano), int(mes), 1)
                m_fim = date(int(ano), int(mes), last_d)
                lot_match = next(
                    (
                        l for l in func_obj.lotacoes
                        if l.uorg_id == int(unidade_id)
                        and l.posto_id is not None
                        and l.data_inicio <= m_fim
                        and (l.data_fim is None or l.data_fim >= m_ini)
                    ),
                    None
                )
                if lot_match:
                    posto_id = lot_match.posto_id
                    data["posto_id"] = posto_id

        existente = await GradeProvider.get_by_funcionario_unidade_mes_ano(
            session, funcionario_id, unidade_id, mes, ano, posto_id=posto_id
        )
        if existente:
            GradeController._garantir_permissao_status_divgp(
                existente, is_admin, "editar ou alterar o status desta escala"
            )
            GradeController._garantir_permissao_posto(existente, scope, "editar esta escala")
            if existente.status in GradeController.STATUS_DEVOLVIDA and not is_admin:
                req_st = (data.get("status") or "").strip()
                if not req_st or req_st in GradeController.STATUS_DEVOLVIDA:
                    data["status"] = "Rascunho"

        if not scope.get("is_admin") and scope.get("nivel") == "POSTO":
            data["status"] = "Rascunho"

        if not is_admin and data.get("status") in GradeController.STATUS_EXCLUSIVOS_DIVGP:
            raise HTTPException(
                status_code=403,
                detail="Somente a DIVGP pode definir o status da escala como Em análise DIVGP, Aprovada ou Publicada."
            )

        dias = data.pop("dias", [])

        # Validação de bloqueio de inclusão de escala em período de férias vigente
        dias = await GradeController._validar_bloqueio_ferias(
            session=session,
            funcionario_id=int(funcionario_id),
            mes=int(mes),
            ano=int(ano),
            dias=dias
        )

        # Validação de regras específicas de negócio por escala
        await GradeController._validar_regras_escala(
            session=session,
            funcionario_id=funcionario_id,
            dias=dias,
            unidade_id=int(unidade_id),
            posto_id=int(posto_id) if posto_id else None,
            mes=int(mes),
            ano=int(ano),
            grade_id_atual=existente.id if existente else None
        )

        # Divergências de carga horária ao cadastrar/editar escala são apenas informativas
        # (o usuário é notificado na interface, sem impedir o salvamento da escala).

        if existente:
            return await GradeProvider.update(session, existente.id, data, dias, username)

        return await GradeProvider.create(session, data, dias, username)

    @staticmethod
    async def update(
        session: AsyncSession,
        id: int,
        data: dict,
        username: str,
        is_admin: bool = False,
        user_groups: Optional[List[str]] = None
    ):
        grade = await GradeProvider.get_by_id(session, id)
        if not grade:
            raise HTTPException(status_code=404, detail="Grade não encontrada.")

        target_uorg_check = int(data.get("unidade_id") or grade.uorg_id)
        target_posto_check = data.get("posto_id") if "posto_id" in data else grade.posto_id
        scope = await GradeController._validar_escopo_usuario(
            session=session,
            username=username,
            user_groups=user_groups,
            is_admin=is_admin,
            unidade_id=grade.uorg_id,
            posto_id=int(grade.posto_id) if grade.posto_id else None,
            acao="editar escalas"
        )
        if target_uorg_check != grade.uorg_id or target_posto_check != grade.posto_id:
            await GradeController._validar_escopo_usuario(
                session=session,
                username=username,
                user_groups=user_groups,
                is_admin=is_admin,
                unidade_id=target_uorg_check,
                posto_id=int(target_posto_check) if target_posto_check else None,
                acao="editar escalas"
            )

        GradeController._garantir_permissao_status_divgp(
            grade, is_admin, "editar ou alterar o status desta escala"
        )
        GradeController._garantir_permissao_posto(grade, scope, "editar esta escala")

        if not scope.get("is_admin") and scope.get("nivel") == "POSTO":
            data["status"] = "Rascunho"

        if not is_admin and data.get("status") in GradeController.STATUS_EXCLUSIVOS_DIVGP:
            raise HTTPException(
                status_code=403,
                detail="Somente a DIVGP pode definir o status da escala como Em análise DIVGP, Aprovada ou Publicada."
            )

        # Quando o órgão de origem ajusta uma escala devolvida, muda automaticamente o status para Em elaboração (Rascunho)
        if grade.status in GradeController.STATUS_DEVOLVIDA and not is_admin:
            req_st = (data.get("status") or "").strip() if "status" in data else ""
            if not req_st or req_st in GradeController.STATUS_DEVOLVIDA:
                data["status"] = "Rascunho"

        permitir_excedente = data.pop("permitir_excedente", False)
        dias = data.pop("dias", None)
        if "carga_horaria_informada" in data and data.get("carga_horaria_informada") is not None:
            try:
                ch_inf_val = round(float(data["carga_horaria_informada"]), 1)
            except (TypeError, ValueError):
                raise HTTPException(
                    status_code=400,
                    detail="Informe um valor numérico válido para a Carga Horária mensal."
                )
            if ch_inf_val <= 0:
                raise HTTPException(
                    status_code=400,
                    detail="A Carga Horária mensal informada deve ser maior que zero."
                )
            data["carga_horaria_informada"] = ch_inf_val
        elif dias is not None:
            ch_existente = getattr(grade, "carga_horaria_informada", None)
            if ch_existente is None or float(ch_existente) <= 0:
                raise HTTPException(
                    status_code=400,
                    detail="A Carga Horária mensal deve ser informada (valor maior que zero) para salvar a escala do colaborador."
                )
        posto_efetivo = data.get("posto_id") if ("posto_id" in data and data.get("posto_id") is not None) else grade.posto_id

        # IMPORTANTE: Se o usuário selecionou um Posto de Serviço diferente do posto gravado nesta grade
        # (e a grade atual já pertencia a outro posto válido), cria ou atualiza a grade daquele novo Posto de Serviço
        # sem apagar ou sobrescrever a grade do posto anterior!
        if (
            posto_efetivo is not None
            and grade.posto_id is not None
            and int(posto_efetivo) != int(grade.posto_id)
        ):
            target_grade_posto = await GradeProvider.get_by_funcionario_unidade_mes_ano(
                session,
                grade.funcionario_id,
                grade.uorg_id,
                grade.mes,
                grade.ano,
                posto_id=int(posto_efetivo)
            )
            if target_grade_posto and target_grade_posto.id != grade.id:
                return await GradeController.update(
                    session=session,
                    id=target_grade_posto.id,
                    data={**data, "dias": dias, "permitir_excedente": permitir_excedente},
                    username=username,
                    is_admin=is_admin
                )
            else:
                return await GradeController.create(
                    session=session,
                    data={
                        "funcionario_id": grade.funcionario_id,
                        "unidade_id": grade.uorg_id,
                        "posto_id": int(posto_efetivo),
                        "mes": grade.mes,
                        "ano": grade.ano,
                        "status": data.get("status") or "Rascunho",
                        "carga_horaria_informada": data.get("carga_horaria_informada") if ("carga_horaria_informada" in data) else grade.carga_horaria_informada,
                        "observacao": data.get("observacao") if ("observacao" in data) else grade.observacao,
                        "permitir_excedente": permitir_excedente,
                        "dias": dias or []
                    },
                    username=username,
                    is_admin=is_admin
                )

        if dias is not None:
            # Validação de bloqueio de inclusão de escala em período de férias vigente
            dias = await GradeController._validar_bloqueio_ferias(
                session=session,
                funcionario_id=grade.funcionario_id,
                mes=grade.mes,
                ano=grade.ano,
                dias=dias
            )

            # Validação de regras específicas de negócio por escala
            await GradeController._validar_regras_escala(
                session=session,
                funcionario_id=grade.funcionario_id,
                dias=dias,
                unidade_id=grade.uorg_id,
                posto_id=int(posto_efetivo) if posto_efetivo else None,
                mes=grade.mes,
                ano=grade.ano,
                grade_id_atual=grade.id
            )

            # Divergências de carga horária ao editar escala são apenas informativas
            # (o usuário é notificado na interface, sem impedir o salvamento da escala).

        atualizado = await GradeProvider.update(session, id, data, dias, username)
        return atualizado

    @staticmethod
    async def delete(
        session: AsyncSession,
        id: int,
        is_admin: bool = False,
        username: Optional[str] = None,
        user_groups: Optional[List[str]] = None
    ):
        grade = await GradeProvider.get_by_id(session, id)
        if not grade:
            raise HTTPException(status_code=404, detail="Grade não encontrada.")

        scope = await GradeController._validar_escopo_usuario(
            session=session,
            username=username,
            user_groups=user_groups,
            is_admin=is_admin,
            unidade_id=grade.uorg_id,
            posto_id=int(grade.posto_id) if grade.posto_id else None,
            acao="excluir escalas"
        )

        GradeController._garantir_permissao_status_divgp(
            grade, is_admin, "excluir esta escala"
        )
        GradeController._garantir_permissao_posto(grade, scope, "excluir esta escala")

        sucesso = await GradeProvider.delete(session, id)
        if not sucesso:
            raise HTTPException(status_code=500, detail="Erro ao excluir a grade.")
        return {"message": "Grade excluída com sucesso."}

    @staticmethod
    async def copy_grade(
        session: AsyncSession,
        data: dict,
        username: str,
        is_admin: bool = False,
        user_groups: Optional[List[str]] = None
    ):
        source_func_id = data.get("source_func_id")
        source_func_ids = data.get("source_func_ids") or []
        source_unidade_id = data.get("source_unidade_id")
        source_mes = data.get("source_mes")
        source_ano = data.get("source_ano")
        target_func_ids = data.get("target_func_ids", [])
        target_unidade_id = data.get("target_unidade_id") or source_unidade_id
        target_posto_id = data.get("target_posto_id")
        target_mes = data.get("target_mes") or source_mes
        target_ano = data.get("target_ano") or source_ano

        if not source_unidade_id or not source_mes or not source_ano:
            raise HTTPException(
                status_code=400,
                detail="Dados de origem (Unidade, Mês, Ano) são obrigatórios."
            )

        scope = await GradeController._validar_escopo_usuario(
            session=session,
            username=username,
            user_groups=user_groups,
            is_admin=is_admin,
            unidade_id=int(target_unidade_id),
            posto_id=int(target_posto_id) if target_posto_id else None,
            acao="copiar/lançar escalas"
        )

        if not source_func_id and not source_func_ids:
            raise HTTPException(
                status_code=400,
                detail="Selecione ao menos um colaborador de origem."
            )

        if not target_func_ids:
            raise HTTPException(
                status_code=400,
                detail="Selecione ao menos um colaborador de destino para copiar a grade."
            )

        # Verificar se algum colaborador de destino já possui grade publicada (imutável) ou em avaliação pela DIVGP
        for t_func_id in target_func_ids:
            t_existente = await GradeProvider.get_by_funcionario_unidade_mes_ano(
                session, t_func_id, target_unidade_id, target_mes, target_ano, posto_id=target_posto_id
            )
            if t_existente:
                GradeController._garantir_permissao_status_divgp(
                    t_existente, is_admin, "sobrescrever ou alterar esta escala"
                )
                GradeController._garantir_permissao_posto(
                    t_existente, scope, "sobrescrever esta escala"
                )

        try:
            return await GradeProvider.copy_grade(
                session=session,
                source_func_id=source_func_id,
                source_unidade_id=source_unidade_id,
                source_mes=source_mes,
                source_ano=source_ano,
                target_func_ids=target_func_ids,
                target_unidade_id=target_unidade_id,
                target_mes=target_mes,
                target_ano=target_ano,
                login=username,
                source_func_ids=source_func_ids,
                target_posto_id=target_posto_id
            )
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))

    @staticmethod
    async def reabrir_grade(session: AsyncSession, id: int, username: str, is_admin: bool = False):
        raise HTTPException(
            status_code=400,
            detail="Escala publicada é definitiva e não pode mais ter o status alterado ou ser reaberta."
        )

    @staticmethod
    async def divgp_set_grade_status(
        session: AsyncSession,
        id: int,
        novo_status: str,
        username: str,
        justificativa: Optional[str] = None,
        user_groups: Optional[List[str]] = None,
        is_admin: bool = False
    ):
        """
        Permite à DIVGP definir o status de uma escala que esteja na fila de aprovação da DIVGP
        (Aguardando_DIVGP, Em_Analise_DIVGP ou Aprovada).
        - Escalas já Publicadas são definitivas e nunca podem ter o status alterado.
        - Se devolvida ('Devolvida'), retorna ao órgão de origem para ajustes com justificativa obrigatória.
        """
        if not is_admin:
            raise HTTPException(
                status_code=403,
                detail="Somente a DIVGP pode alterar o status das escalas no Portal DIVGP."
            )

        grade = await GradeProvider.get_by_id(session, id)
        if not grade:
            raise HTTPException(status_code=404, detail="Grade não encontrada.")

        GradeController._garantir_nao_publicada(grade)

        if grade.status not in GradeController.STATUS_AVALIACAO_DIVGP:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Somente escalas encaminhadas para aprovação da DIVGP (Aguardando DIVGP, Em análise DIVGP ou Aprovada) "
                    f"podem ter o status alterado no Portal DIVGP. Status atual: {grade.status}."
                )
            )

        status_norm = (novo_status or "").strip()
        if status_norm == "Devolvida_Correcao":
            status_norm = "Devolvida"

        permitidos = ("Aguardando_DIVGP", "Em_Analise_DIVGP", "Aprovada", "Publicada", "Devolvida")
        if status_norm not in permitidos:
            raise HTTPException(
                status_code=400,
                detail=f"Status inválido para avaliação DIVGP: '{novo_status}'. Permitidos: {', '.join(permitidos)}."
            )

        if status_norm == grade.status:
            return grade

        if status_norm == "Em_Analise_DIVGP":
            return await GradeController.iniciar_analise_divgp(
                session=session, id=id, username=username, observacao=justificativa, is_admin=True
            )
        if status_norm == "Aprovada":
            return await GradeController.aprovar_grade(
                session=session, id=id, username=username, observacao=justificativa, is_admin=True
            )
        if status_norm == "Publicada":
            return await GradeController.publish_grade(
                session=session, id=id, username=username, user_groups=user_groups, is_admin=True
            )
        if status_norm == "Devolvida":
            return await GradeController.devolver_grade(
                session=session, id=id, username=username, motivo=justificativa, user_groups=user_groups, is_admin=True
            )

        # Transição para Aguardando_DIVGP (ex: Em_Analise_DIVGP ou Aprovada -> Aguardando_DIVGP)
        status_ant = grade.status
        agora = datetime.now()
        grade.status = "Aguardando_DIVGP"
        grade.login = username
        await GradeProvider.registrar_movimentacao(
            session=session,
            grade=grade,
            status_anterior=status_ant,
            status_novo="Aguardando_DIVGP",
            acao="ALTERACAO_STATUS_DIVGP",
            usuario=username,
            justificativa=justificativa or f"Status ajustado pela DIVGP de {status_ant} para Aguardando_DIVGP",
            data_hora=agora
        )
        await registrar_log(
            session=session,
            usuario=username,
            tela="Painel DIVGP",
            tabela="grades",
            operacao="ALTERACAO_STATUS_DIVGP",
            registro_id=id,
            dados_anteriores={"status": status_ant},
            dados_posteriores={"status": "Aguardando_DIVGP", "justificativa": justificativa}
        )
        await session.commit()
        return await GradeProvider.get_by_id(session, id)

    @staticmethod
    async def divgp_set_status_lote(
        session: AsyncSession,
        grade_ids: List[int],
        novo_status: str,
        username: str,
        justificativa: Optional[str] = None,
        user_groups: Optional[List[str]] = None,
        is_admin: bool = False
    ) -> Dict[str, Any]:
        """
        Atualiza em lote no Portal DIVGP o status de múltiplas escalas que estão na fila de aprovação da DIVGP.
        """
        if not is_admin:
            raise HTTPException(
                status_code=403,
                detail="Somente a DIVGP pode alterar o status em lote no Portal DIVGP."
            )
        if not grade_ids:
            raise HTTPException(status_code=400, detail="Selecione ao menos uma escala para atualizar o status.")

        status_norm = (novo_status or "").strip()
        if status_norm == "Devolvida_Correcao":
            status_norm = "Devolvida"
        if status_norm == "Devolvida" and (not justificativa or len(justificativa.strip()) < 3):
            raise HTTPException(
                status_code=400,
                detail="É obrigatório informar uma justificativa (mínimo de 3 caracteres) para devolver escalas para correção."
            )

        atualizadas = 0
        ignoradas = 0
        erros: List[str] = []

        for gid in dict.fromkeys(int(x) for x in grade_ids):
            try:
                grade = await GradeProvider.get_by_id(session, gid)
                if not grade:
                    erros.append(f"Escala #{gid}: não encontrada.")
                    continue
                if grade.status == status_norm:
                    ignoradas += 1
                    continue
                await GradeController.divgp_set_grade_status(
                    session=session,
                    id=gid,
                    novo_status=status_norm,
                    username=username,
                    justificativa=justificativa,
                    user_groups=user_groups,
                    is_admin=True
                )
                atualizadas += 1
            except HTTPException as exc:
                nome = grade.funcionario.nome if (grade and getattr(grade, "funcionario", None)) else f"Escala #{gid}"
                erros.append(f"{nome}: {exc.detail}")

        if atualizadas == 0 and erros:
            raise HTTPException(
                status_code=400,
                detail="Nenhuma escala pôde ser atualizada: " + " | ".join(erros[:5])
            )

        msg = f"{atualizadas} escala(s) atualizada(s) para '{status_norm}'."
        if ignoradas > 0:
            msg += f" {ignoradas} já estava(m) nesse status."
        if erros:
            msg += f" {len(erros)} não pôde(puderam) ser atualizada(s)."

        return {
            "message": msg,
            "total_atualizadas": atualizadas,
            "total_ignoradas": ignoradas,
            "erros": erros
        }
