from typing import List, Optional, Dict, Any
from datetime import date, datetime
import calendar
import json
import re
from sqlalchemy import select, update, delete, and_, or_, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.models.grade import Grade, GradeDia, GradeMovimentacao, UnidadePublicacaoVersao
from src.models.funcionario import Funcionario
from src.models.funcionario_lotacao import FuncionarioLotacao
from src.models.funcionario_ferias import FuncionarioFerias
from src.models.feriado import Feriado
from src.models.cargo import Cargo
from src.models.escala import Escala
from src.models.uorg import Uorg
from src.models.unidade import Unidade
from src.models.posto import Posto

class GradeProvider:
    # Mapeamento de turnos de diaristas (em horas trabalhadas por dia)
    TURNOS_DIARISTA_MAP: Dict[str, float] = {
        "M8": 4.0, "M10": 4.0, "M26": 4.0, "T10": 4.0, "T11": 4.0,
        "T25": 4.0, "T26": 4.0, "T27": 4.0, "N11": 4.0, "M4": 4.0, "T4": 4.0, "4H": 4.0, "FE4": 4.0, "AFIN4": 4.0,
        "M1": 4.0, "M2": 4.0, "M3": 4.0, "M5": 4.0, "M19": 4.0,
        "T1": 4.0, "T2": 4.0, "T3": 4.0, "T5": 4.0, "T9": 4.0,
        "P5H7I": 5.0, "5H": 5.0, "FE5": 5.0, "M13": 5.0, "M18": 5.0, "T14": 5.0, "T18": 6.0,
        "M": 6.0, "M6": 6.0, "MANHA": 6.0, "MANHÃ": 6.0, "M15": 6.0, "M17": 6.0,
        "M9": 6.0, "M11": 6.0, "M12": 6.0, "M14": 6.0, "M20": 6.0,
        "T": 6.0, "T6": 6.0, "TARDE": 6.0, "T15": 6.0, "T17": 6.0,
        "T7": 6.0, "T12": 6.0, "T13": 6.0, "T16": 6.0, "T20": 6.0,
        "T19": 6.0, "T28": 6.0, "TN2": 6.0, "TN3": 6.0, "TN4": 6.0,
        "MT9": 6.0, "MT10": 6.0,
        "AFIN6": 6.0, "FD6": 6.0, "FE6": 6.0, "6H": 6.0,
        "AFIN7": 7.0, "7H": 7.0, "FE7": 7.0,

        "MT": 8.0, "MT1": 8.0, "MT2": 8.0, "MT3": 8.0, "MT4": 8.0, "MT5": 8.0,
        "MT6": 8.0, "MT7": 8.0, "MT8": 8.0, "MT11": 8.0, "MT12": 8.0, "MT13": 8.0,
        "MT14": 8.0, "MT15": 8.0, "MT16": 8.0, "MT17": 8.0, "MT18": 8.0, "MT19": 8.0,
        "MT20": 8.0, "MT21": 8.0, "MT22": 8.0, "MT23": 8.0, "MT24": 8.0, "MT25": 8.0,
        "MT26": 8.0, "MT27": 8.0, "MT28": 8.0, "MT29": 8.0, "MT30": 8.0, "MT31": 8.0,
        "MT32": 8.0, "MT33": 8.0, "MT34": 8.0, "MT35": 8.0, "MT36": 8.0, "MT37": 8.0,
        "MT38": 8.0, "MT39": 8.0, "MT40": 8.0, "MT41": 8.0, "MT42": 8.0, "MT43": 8.0,
        "MT44": 8.0, "MT45": 8.0, "MT46": 8.0, "MT47": 8.0, "MT48": 8.0, "MT49": 8.0,
        "ADM": 8.0, "D8": 8.0, "8H": 8.0, "P8H13I": 8.0, "P8H14I": 8.0,
        "PM8H7": 8.0, "PM8H8": 8.0, "AFIN8": 8.0, "FD8": 8.0, "FE8": 8.0,
    }

    # Mapeamento de turnos de plantonistas (em horas trabalhadas por plantão)
    TURNOS_PLANTONISTA_MAP: Dict[str, float] = {
        "PM10H7": 10.0, "PM10H8": 10.0, "10H": 10.0, "FE10": 10.0,
        "D": 12.0, "D1": 12.0, "D2": 12.0, "D3": 12.0, "D4": 12.0, "D5": 12.0, "D6": 12.0, "D7": 12.0, "D9": 12.0,
        "SD": 12.0, "DIA": 12.0, "DIURNO": 12.0,
        "P12D": 12.0, "12X36": 12.0, "P12": 12.0, "DA12": 12.0, "M7": 12.0,
        # Plantões noturnos que cobrem 22h–05h (+1h de redução ficta da hora noturna: 12h -> 13h)
        "N": 13.0, "N1": 13.0, "N2": 13.0, "N3": 13.0, "N4": 13.0, "N5": 13.0, "N6": 13.0, "N7": 13.0, "N8": 13.0, "N9": 13.0,
        "SN": 13.0, "NOITE": 13.0, "NOTURNO": 13.0, "P12N": 13.0, "12H": 12.0,
        "FE12": 12.0, "FE12D": 12.0, "FE12N": 13.0, "SOB": 12.0, "SOB12": 12.0,
        "M16": 16.0, "PMHD16": 16.0, "16H": 16.0, "FE16": 16.0, "DA16": 16.0,
        "PM18H7": 18.0, "PM18H8": 18.0, "18H": 18.0, "FE18": 18.0, "DA18": 18.0,
        "PM20H7": 20.0, "PM20H8": 20.0, "20H": 20.0, "FE20": 20.0,
        # Plantões 24h diurno+noturno (DN* cobrem 22h–05h: 24h -> 25h)
        "PM1": 24.0, "P24": 24.0, "24H": 24.0, "FE24": 24.0, "DN": 25.0,
        "DN1": 25.0, "DN2": 25.0, "DN3": 25.0, "DN4": 25.0, "DN5": 25.0, "DN6": 25.0, "SOB24": 24.0,
    }

    # Mapeamento de grupos equivalentes de status do fluxo de aprovação
    STATUS_EQUIVALENTES: Dict[str, List[str]] = {
        "Rascunho": ["Rascunho", "Em_Elaboracao", "Em elaboração"],
        "Em_Elaboracao": ["Rascunho", "Em_Elaboracao", "Em elaboração"],
        "Enviada_Superior": ["Enviada_Superior", "Enviada", "Aguardando_Revisao", "Aguardando revisão"],
        "Aguardando_Revisao": ["Enviada_Superior", "Enviada", "Aguardando_Revisao", "Aguardando revisão"],
        "Em_Revisao": ["Em_Revisao", "Em revisão"],
        "Aguardando_DIVGP": ["Aguardando_DIVGP", "Aguardando DIVGP"],
        "Em_Analise_DIVGP": ["Em_Analise_DIVGP", "Em análise DIVGP"],
        "Devolvida": ["Devolvida", "Devolvida_Correcao", "Devolvida para correção"],
        "Devolvida_Correcao": ["Devolvida", "Devolvida_Correcao", "Devolvida para correção"],
        "Aprovada": ["Aprovada"],
        "Publicada": ["Publicada"],
    }

    @staticmethod
    def status_corresponde(status_atual: Optional[str], status_filtro: Optional[str]) -> bool:
        if not status_filtro or status_filtro == "Todos":
            return True
        s_atual = (status_atual or "Pendente").strip()
        s_filtro = status_filtro.strip()
        if s_atual == s_filtro:
            return True
        equivalentes = GradeProvider.STATUS_EQUIVALENTES.get(s_filtro, [s_filtro])
        return s_atual in equivalentes

    @staticmethod
    def is_feriado_oficial(feriado_tipo: Optional[str], feriado_nome: Optional[str] = None) -> bool:
        """
        Retorna True quando o registro da tabela de feriados representa feriado oficial
        (Nacional, Estadual ou Municipal), excluindo Pontos Facultativos.
        """
        tipo_txt = (feriado_tipo or "").strip().lower()
        nome_txt = (feriado_nome or "").strip().lower()
        if "facultativo" in tipo_txt or "facultativo" in nome_txt:
            return False
        return True

    @staticmethod
    def is_vinculo_rju(vinculo_nome: Optional[str]) -> bool:
        """Retorna True quando o vínculo do colaborador é RJU (inclui RJU / Cedido - RJU)."""
        return "RJU" in (vinculo_nome or "").strip().upper()

    @staticmethod
    def obter_regime_regra_mensal(carga_horaria_semanal: int, vinculo_nome: Optional[str] = None) -> Optional[str]:
        """
        Identifica a regra mensal específica por carga semanal e vínculo:
        - 'ASSISTENCIAL_24H': 24h/sem -> 4h seg–sáb, descontando domingos e feriados oficiais.
        - 'RJU_6H_SEG_SEX': RJU 30h ou 36h/sem -> 6h seg–sex, descontando sábados, domingos e feriados oficiais.
        - 'EBSERH_6H_SEG_SAB': EBSERH/CLT 36h/sem -> 6h seg–sáb, descontando domingos e feriados oficiais.
        """
        if carga_horaria_semanal == 24:
            return "ASSISTENCIAL_24H"
        if GradeProvider.is_vinculo_rju(vinculo_nome):
            if carga_horaria_semanal in (30, 36):
                return "RJU_6H_SEG_SEX"
        else:
            if carga_horaria_semanal == 36:
                return "EBSERH_6H_SEG_SAB"
        return None

    @staticmethod
    def calcular_dias_computaveis_24h(ano: int, mes: int, feriados_oficiais_dias: set) -> int:
        """
        Calcula a quantidade de dias de segunda a sábado (weekday < 6) no mês,
        descontando domingos e feriados oficiais (usado em 24h = 4h/dia e EBSERH 36h = 6h/dia).
        """
        _, last_day = calendar.monthrange(ano, mes)
        return sum(
            1
            for d_num in range(1, last_day + 1)
            if date(ano, mes, d_num).weekday() < 6 and d_num not in feriados_oficiais_dias
        )

    @staticmethod
    def calcular_dias_seg_sex_sem_feriados(ano: int, mes: int, feriados_oficiais_dias: set) -> int:
        """
        Calcula a quantidade de dias de segunda a sexta (weekday < 5) no mês,
        descontando sábados, domingos e feriados oficiais (usado em RJU 30h/36h = 6h/dia).
        """
        _, last_day = calendar.monthrange(ano, mes)
        return sum(
            1
            for d_num in range(1, last_day + 1)
            if date(ano, mes, d_num).weekday() < 5 and d_num not in feriados_oficiais_dias
        )

    @staticmethod
    def obter_horas_diarista_colaborador(
        siglas: List[Optional[str]],
        escala_padrao: Optional[str] = None,
        carga_horaria_semanal: int = 40
    ) -> float:
        """
        Determina a carga horária diária de diarista do colaborador com base nos turnos
        alocados na grade (ou escala padrão).
        Retorna > 0.0 quando o colaborador atua como diarista (5x2), ou 0.0 quando é
        plantonista (12h/24h) ou profissional assistencial 24h/sem (regra dedicada seg-sáb 4h).
        """
        if carga_horaria_semanal == 24:
            return 0.0

        contagem_horas: Dict[float, int] = {}
        qtd_diarista = 0
        qtd_plantonista = 0
        tem_feriado_ou_ferias = False

        codigos_auxiliares_diarista = {"FD", "FD0", "FD6", "FD8", "FE4", "FE5", "FE6", "FE7", "FE8"}
        codigos_auxiliares_plantonista = {"FE10", "FE12", "FE12D", "FE12N", "FE16", "FE18", "FE20", "FE24"}

        for s in siglas:
            if not s:
                continue
            s_up = s.strip().upper()
            if s_up in GradeProvider.TURNOS_PLANTONISTA_MAP:
                qtd_plantonista += 1
            elif s_up in GradeProvider.TURNOS_DIARISTA_MAP and s_up not in codigos_auxiliares_diarista:
                h = GradeProvider.TURNOS_DIARISTA_MAP[s_up]
                contagem_horas[h] = contagem_horas.get(h, 0) + 1
                qtd_diarista += 1
            elif s_up in ("FR", "FD", "FD0", "FD6", "FD8", "FER", "FERIADO", "FE", "FERIAS", "FÉRIAS") or s_up in codigos_auxiliares_diarista:
                tem_feriado_ou_ferias = True

        # Se o colaborador possui turnos de plantonista (ex: D6, N8) em maior ou igual quantidade que diarista,
        # OU possui jornada mista (ex: médico 24h com plantão 12h D6 em um dia e ambulatório/enfermaria 6h em outro dia),
        # o cálculo mensal usa a regra proporcional de semanas (CH semanal * dias / 7) sem cobrar feriados não trabalhados.
        if qtd_plantonista > 0 and (qtd_plantonista >= qtd_diarista or carga_horaria_semanal == 24):
            return 0.0

        # Se possui turnos efetivos de diarista na grade, usa a duração predominante
        if contagem_horas:
            return max(contagem_horas.items(), key=lambda item: item[1])[0]

        # Se a escala padrão do cadastro for explicitamente de diarista (sem confundir D6/D de 12h)
        if escala_padrao:
            esc_up = escala_padrao.strip().upper()
            if esc_up in GradeProvider.TURNOS_DIARISTA_MAP:
                return GradeProvider.TURNOS_DIARISTA_MAP[esc_up]
            if any(term in esc_up for term in ["DIARISTA", "5X2", "ADM", "SEG-SEX", "40H", "30H", "20H"]):
                return round(carga_horaria_semanal / 5.0, 1)

        # Se possui apenas férias/feriados na grade e nenhum plantão 12h/24h
        if tem_feriado_ou_ferias and qtd_plantonista == 0:
            if carga_horaria_semanal >= 40:
                return 8.0
            if carga_horaria_semanal == 24:
                return 4.8
            if carga_horaria_semanal <= 20:
                return 4.0
            return 6.0

        return 0.0

    @staticmethod
    def obter_horas_abono_colaborador(
        siglas: List[Optional[str]],
        escala_padrao: Optional[str] = None,
        carga_horaria_semanal: int = 40,
        horas_diarista: float = 0.0
    ) -> float:
        """
        Determina a carga horária correspondente ao dia do colaborador para fins de contabilização
        do código único ABONO (sem faixa fixa de horas):
        - Para Diarista (horas_diarista > 0): contabiliza a jornada diária do diarista (ex: 4h, 6h, 8h).
        - Para Plantonista (horas_diarista == 0): contabiliza a jornada do plantão predominante na escala
          do colaborador (ou da escala padrão do cadastro, ex: 12h).
        """
        if horas_diarista > 0:
            return float(horas_diarista)

        contagem_plantao: Dict[float, int] = {}
        contagem_diarista: Dict[float, int] = {}
        codigos_auxiliares = {"FD", "FD0", "FD6", "FD8", "FE4", "FE5", "FE6", "FE7", "FE8"}
        for s in siglas:
            if not s:
                continue
            s_up = s.strip().upper()
            if s_up in GradeProvider.TURNOS_PLANTONISTA_MAP:
                h = GradeProvider.TURNOS_PLANTONISTA_MAP[s_up]
                contagem_plantao[h] = contagem_plantao.get(h, 0) + 1
            elif s_up in GradeProvider.TURNOS_DIARISTA_MAP and s_up not in codigos_auxiliares:
                h = GradeProvider.TURNOS_DIARISTA_MAP[s_up]
                contagem_diarista[h] = contagem_diarista.get(h, 0) + 1

        if contagem_plantao:
            return float(max(contagem_plantao.items(), key=lambda item: item[1])[0])
        if contagem_diarista:
            return float(max(contagem_diarista.items(), key=lambda item: item[1])[0])

        if escala_padrao:
            esc_up = escala_padrao.strip().upper()
            if esc_up in GradeProvider.TURNOS_PLANTONISTA_MAP:
                return float(GradeProvider.TURNOS_PLANTONISTA_MAP[esc_up])
            if esc_up in GradeProvider.TURNOS_DIARISTA_MAP:
                return float(GradeProvider.TURNOS_DIARISTA_MAP[esc_up])

        if carga_horaria_semanal >= 40:
            return 8.0
        if carga_horaria_semanal <= 20:
            return 4.0
        return 6.0

    @staticmethod
    def calcular_horas_turno(
        sigla: Optional[str],
        escala: Optional[Escala] = None,
        horas_diarista: float = 0.0,
        horas_ferias_dia: float = 0.0,
        is_dia_util_semana: bool = True,
        horas_abono_dia: float = 0.0
    ) -> float:
        """
        Calcula as horas trabalhadas para uma determinada sigla/escala.
        - Para Diarista (horas_diarista > 0): Feriado (FR, FD, FD0, FD6, FER) e Férias (FE)
          em dias de semana (seg-sex) contabilizam a jornada diária do diarista.
        - Para Plantonista (horas_diarista == 0): Feriado sem plantão (FR, FD0) conta 0h,
          e quando há plantão no dia do feriado (ex: D6, N8) conta normalmente as horas do plantão.
        - Para ABONO (código único sem carga horária fixa própria): contabiliza a carga horária
          correspondente ao dia do colaborador (horas_abono_dia ou horas_diarista).
        """
        if not sigla:
            return 0.0
        sigla_upper = sigla.strip().upper()

        # Código único ABONO (e compatibilidade com registros legados AB/AB*):
        # Contabiliza a carga horária correspondente ao dia do colaborador
        if sigla_upper in ("ABONO", "AB") or sigla_upper.startswith("AB"):
            if horas_abono_dia > 0:
                return float(horas_abono_dia)
            if horas_diarista > 0:
                return float(horas_diarista)
            return 0.0

        # Folga diarista compensada com carga explícita
        if sigla_upper == "FD6":
            return float(horas_diarista) if (horas_diarista > 0 and is_dia_util_semana) else (6.0 if is_dia_util_semana else 0.0)
        if sigla_upper == "FD8":
            return float(horas_diarista) if (horas_diarista > 0 and is_dia_util_semana) else (8.0 if is_dia_util_semana else 0.0)

        # Marcação de feriado (FR, FD, FD0, FER, FERIADO):
        # Feriado sem turno efetivo contabiliza 0h para todos os colaboradores (a CH mensal informada já desconta feriados).
        if sigla_upper in ["FR", "FD", "FD0", "FER", "FERIADO"]:
            return 0.0

        # Férias genéricas (FE): contabiliza horas_ferias_dia (já filtrado por dias computáveis pelo chamador)
        if sigla_upper in ["FE", "FERIAS", "FÉRIAS"]:
            if horas_ferias_dia > 0:
                return float(horas_ferias_dia)
            return 0.0

        # Códigos de Compensação de Horas (CH6, CH12, CH12D, CH12N, CH4, CH8, CH, AC, etc.)
        # Todos os códigos de compensação entram no cálculo de carga horária da grade.
        # Turnos noturnos (ex: CH12N) recebem +1h pela hora noturna reduzida (12h -> 13h).
        m_ch = re.match(r"^CH(\d+(?:\.\d+)?)([DN])?$", sigla_upper)
        if m_ch:
            horas_ch = float(m_ch.group(1))
            sufixo_ch = m_ch.group(2)
            if sufixo_ch == "N":
                horas_ch += 1.0
            return round(horas_ch, 1)

        if sigla_upper in ("CH", "AC"):
            if horas_abono_dia > 0:
                return float(horas_abono_dia)
            if horas_diarista > 0:
                return float(horas_diarista)
            return 0.0

        # Mapeamentos padronizados de turnos de diaristas e plantonistas (inclui FE6, FE8, FE12, FE12D, etc.)
        if sigla_upper in GradeProvider.TURNOS_DIARISTA_MAP:
            return GradeProvider.TURNOS_DIARISTA_MAP[sigla_upper]
        if sigla_upper in GradeProvider.TURNOS_PLANTONISTA_MAP:
            return GradeProvider.TURNOS_PLANTONISTA_MAP[sigla_upper]

        # Folgas, Recesso e Afastamentos -> 0h
        if (
            sigla_upper in ["F", "FOLGA", "RC", "RECESSO", "LM", "LP", "A", "FJ", "LIC", "PC1"]
            or sigla_upper.startswith("FOLGA")
        ):
            return 0.0

        # Se houver objeto de escala com horários definidos
        if escala and escala.inicio_jornada and escala.fim_jornada:
            ini = escala.inicio_jornada
            fim = escala.fim_jornada
            ini_min = ini.hour * 60 + ini.minute
            fim_min = fim.hour * 60 + fim.minute
            if fim_min == ini_min:
                return 24.0 if "24" in (escala.descricao or "") else 0.0
            if fim_min > ini_min:
                horas_calc = (fim_min - ini_min) / 60.0
            else:  # cruza meia-noite (ex: 19h às 07h -> 12h + 1h noturna se cobrir 22h–05h)
                horas_calc = (24 * 60 - ini_min + fim_min) / 60.0
                if ini_min <= 22 * 60 and fim_min >= 5 * 60:
                    horas_calc += 1.0
            # Tolerância de 15 minutos de ponto (ex: 07:00 às 13:15 -> 6.0h)
            if abs(horas_calc - round(horas_calc)) <= 0.25:
                return float(round(horas_calc))
            return round(horas_calc, 1)

        return 6.0

    @staticmethod
    def calcular_teto_mensal(
        carga_horaria_semanal: int,
        total_dias_mes: int,
        dias_uteis: int,
        is_diarista: bool,
        dias_computaveis_24h: Optional[int] = None,
        vinculo_nome: Optional[str] = None,
        dias_seg_sex_sem_feriados: Optional[int] = None
    ) -> float:
        """
        Calcula a carga horária mensal sugerida/contratual do colaborador pelas regras vigentes:
        - Assistenciais 24h/sem: 4h/dia de segunda a sábado, descontando domingos e feriados oficiais.
        - EBSERH/CLT 36h/sem: 6h/dia de segunda a sábado, descontando domingos e feriados oficiais.
        - RJU 30h/36h/sem: 6h/dia de segunda a sexta, descontando sábados, domingos e feriados oficiais.
        - Demais diaristas (5x2): dias úteis (seg-sex) x (carga semanal / 5).
        - Demais plantonistas / geral: proporcional às semanas do mês (CH semanal * dias / 7).
        """
        regime_regra = GradeProvider.obter_regime_regra_mensal(carga_horaria_semanal, vinculo_nome)
        if regime_regra == "ASSISTENCIAL_24H" and dias_computaveis_24h is not None:
            return round(dias_computaveis_24h * 4.0, 1)
        if regime_regra == "EBSERH_6H_SEG_SAB" and dias_computaveis_24h is not None:
            return round(dias_computaveis_24h * 6.0, 1)
        if regime_regra == "RJU_6H_SEG_SEX" and dias_seg_sex_sem_feriados is not None:
            return round(dias_seg_sex_sem_feriados * 6.0, 1)
        if is_diarista:
            # Diaristas: dias úteis x (carga semanal / 5)
            horas_dia = carga_horaria_semanal / 5.0
            return round(dias_uteis * horas_dia, 1)
        else:
            # Plantonistas / Geral: proporcional às semanas do mês (CH semanal * dias / 7)
            return round((carga_horaria_semanal * total_dias_mes) / 7.0, 1)

    @staticmethod
    async def get_by_id(session: AsyncSession, id: int) -> Optional[Grade]:
        stmt = select(Grade).options(
            selectinload(Grade.funcionario).selectinload(Funcionario.cargo),
            selectinload(Grade.funcionario).selectinload(Funcionario.escala),
            selectinload(Grade.funcionario).selectinload(Funcionario.vinculo),
            selectinload(Grade.uorg).selectinload(Uorg.uorg_pai),
            selectinload(Grade.posto),
            selectinload(Grade.dias).selectinload(GradeDia.escala),
            selectinload(Grade.movimentacoes)
        ).where(Grade.id == id).execution_options(populate_existing=True)
        result = await session.execute(stmt)
        return result.scalars().first()

    @staticmethod
    async def registrar_movimentacao(
        session: AsyncSession,
        grade: Grade,
        status_anterior: Optional[str],
        status_novo: str,
        acao: str,
        usuario: str,
        justificativa: Optional[str] = None,
        data_hora: Optional[datetime] = None
    ) -> GradeMovimentacao:
        mov = GradeMovimentacao(
            grade_id=grade.id,
            uorg_id=grade.uorg_id,
            mes=grade.mes,
            ano=grade.ano,
            status_anterior=status_anterior,
            status_novo=status_novo,
            acao=acao,
            usuario=usuario,
            justificativa=justificativa,
            data_hora=data_hora or datetime.now()
        )
        session.add(mov)
        return mov

    @staticmethod
    async def get_historico_grade(session: AsyncSession, grade_id: int) -> List[Dict[str, Any]]:
        stmt = (
            select(GradeMovimentacao, Funcionario.nome, Funcionario.matricula)
            .join(Grade, Grade.id == GradeMovimentacao.grade_id)
            .join(Funcionario, Funcionario.id == Grade.funcionario_id)
            .where(GradeMovimentacao.grade_id == grade_id)
            .order_by(GradeMovimentacao.data_hora.desc(), GradeMovimentacao.id.desc())
        )
        res = await session.execute(stmt)
        items = []
        for mov, func_nome, func_mat in res.all():
            items.append({
                "id": mov.id,
                "grade_id": mov.grade_id,
                "uorg_id": mov.uorg_id,
                "mes": mov.mes,
                "ano": mov.ano,
                "funcionario_nome": func_nome,
                "funcionario_matricula": func_mat,
                "status_anterior": mov.status_anterior,
                "status_novo": mov.status_novo,
                "acao": mov.acao,
                "usuario": mov.usuario,
                "justificativa": mov.justificativa,
                "data_hora": mov.data_hora.isoformat() if mov.data_hora else None
            })
        return items

    @staticmethod
    async def get_historico_lote_unidade(
        session: AsyncSession,
        unidade_id: int,
        mes: int,
        ano: int
    ) -> List[Dict[str, Any]]:
        stmt = (
            select(GradeMovimentacao, Funcionario.nome, Funcionario.matricula)
            .join(Grade, Grade.id == GradeMovimentacao.grade_id)
            .join(Funcionario, Funcionario.id == Grade.funcionario_id)
            .where(
                and_(
                    GradeMovimentacao.uorg_id == unidade_id,
                    GradeMovimentacao.mes == mes,
                    GradeMovimentacao.ano == ano
                )
            )
            .order_by(GradeMovimentacao.data_hora.desc(), GradeMovimentacao.id.desc())
        )
        res = await session.execute(stmt)
        items = []
        for mov, func_nome, func_mat in res.all():
            items.append({
                "id": mov.id,
                "grade_id": mov.grade_id,
                "uorg_id": mov.uorg_id,
                "mes": mov.mes,
                "ano": mov.ano,
                "funcionario_nome": func_nome,
                "funcionario_matricula": func_mat,
                "status_anterior": mov.status_anterior,
                "status_novo": mov.status_novo,
                "acao": mov.acao,
                "usuario": mov.usuario,
                "justificativa": mov.justificativa,
                "data_hora": mov.data_hora.isoformat() if mov.data_hora else None
            })
        return items

    @staticmethod
    async def get_by_funcionario_unidade_mes_ano(
        session: AsyncSession, 
        funcionario_id: int, 
        unidade_id: int, 
        mes: int, 
        ano: int,
        posto_id: Optional[int] = None
    ) -> Optional[Grade]:
        stmt = select(Grade).options(
            selectinload(Grade.dias).selectinload(GradeDia.escala)
        ).where(
            and_(
                Grade.funcionario_id == funcionario_id,
                Grade.uorg_id == unidade_id,
                Grade.mes == mes,
                Grade.ano == ano
            )
        )
        result = await session.execute(stmt)
        grades_unit = result.scalars().all()
        if not grades_unit:
            return None

        if posto_id is not None:
            # 1. Busca exata pela grade deste posto de serviço
            match_posto = next((g for g in grades_unit if g.posto_id == int(posto_id)), None)
            if match_posto:
                return match_posto
            # 2. Compatibilidade com registros legados sem posto_id preenchido (se for o único registro e estiver com posto_id None)
            if len(grades_unit) == 1 and grades_unit[0].posto_id is None:
                return grades_unit[0]
            return None

        # Se posto_id não foi informado, prefere grade com posto_id None ou a primeira da unidade
        match_none = next((g for g in grades_unit if g.posto_id is None), None)
        return match_none or grades_unit[0]

    @staticmethod
    async def get_matrix_data(
        session: AsyncSession,
        unidade_id: Optional[int],
        mes: int,
        ano: int,
        cargo_id: Optional[int] = None,
        search_term: Optional[str] = None,
        status_filter: Optional[str] = None,
        apenas_publicadas: bool = False,
        posto_id: Optional[int] = None,
        incluir_subordinadas: bool = True
    ) -> List[Dict[str, Any]]:
        """
        Retorna a lista consolidada de colaboradores lotados na unidade (ou geral se sem unidade),
        com suas grades mensais preenchidas (se houver), férias no período e outras lotações.
        Se apenas_publicadas for True (visão DIVGP.), apenas grades com status 'Publicada' são exibidas.
        Se incluir_subordinadas for True e unidade_id fornecida, busca em todas as UORGs filhas hierarquicamente.
        """
        _, last_day = calendar.monthrange(ano, mes)
        start_of_month = date(ano, mes, 1)
        end_of_month = date(ano, mes, last_day)

        target_uorg_ids = []
        if unidade_id:
            if incluir_subordinadas:
                from src.providers.uorg_provider import UorgProvider
                target_uorg_ids = await UorgProvider.get_descendant_ids(session, unidade_id)
            else:
                target_uorg_ids = [unidade_id]

        # 1. Buscar Funcionários com lotação ativa na unidade/posto no mês OU com grade salva na unidade/posto no mês
        func_ids_in_unit = []
        if target_uorg_ids or posto_id:
            lotacao_subqueries = [
                FuncionarioLotacao.data_inicio <= end_of_month,
                or_(
                    FuncionarioLotacao.data_fim.is_(None),
                    FuncionarioLotacao.data_fim >= start_of_month
                )
            ]
            if target_uorg_ids:
                lotacao_subqueries.append(FuncionarioLotacao.uorg_id.in_(target_uorg_ids))
            if posto_id:
                lotacao_subqueries.append(FuncionarioLotacao.posto_id == posto_id)

            stmt_lotacoes = (
                select(FuncionarioLotacao.funcionario_id)
                .where(and_(*lotacao_subqueries))
                .distinct()
            )
            result_lotacoes = await session.execute(stmt_lotacoes)
            lot_ids = set(result_lotacoes.scalars().all())

            grade_subqueries = [
                Grade.mes == mes,
                Grade.ano == ano
            ]
            if target_uorg_ids:
                grade_subqueries.append(Grade.uorg_id.in_(target_uorg_ids))
            if posto_id:
                grade_subqueries.append(Grade.posto_id == posto_id)

            stmt_grades_func = (
                select(Grade.funcionario_id)
                .where(and_(*grade_subqueries))
                .distinct()
            )
            result_grades_func = await session.execute(stmt_grades_func)
            grade_func_ids = set(result_grades_func.scalars().all())

            func_ids_in_unit = list(lot_ids.union(grade_func_ids))

            if not func_ids_in_unit:
                return []

        # 1.1 Buscar Feriados cadastrados no mês/ano
        stmt_feriados = (
            select(Feriado)
            .where(
                and_(
                    Feriado.data >= start_of_month,
                    Feriado.data <= end_of_month
                )
            )
        )
        result_feriados = await session.execute(stmt_feriados)
        feriados_mes = result_feriados.scalars().all()
        feriados_map = {f.data.day: f.nome for f in feriados_mes}
        feriados_oficiais_dias = {
            f.data.day
            for f in feriados_mes
            if GradeProvider.is_feriado_oficial(f.tipo, f.nome)
        }
        dias_computaveis_24h = GradeProvider.calcular_dias_computaveis_24h(
            ano=ano,
            mes=mes,
            feriados_oficiais_dias=feriados_oficiais_dias
        )
        dias_seg_sex_sem_feriados = GradeProvider.calcular_dias_seg_sex_sem_feriados(
            ano=ano,
            mes=mes,
            feriados_oficiais_dias=feriados_oficiais_dias
        )

        # 2. Buscar dados completos dos funcionários
        func_filters = []
        if unidade_id or posto_id:
            func_filters.append(Funcionario.id.in_(func_ids_in_unit))
        if cargo_id:
            func_filters.append(Funcionario.cargo_id == cargo_id)
        if search_term:
            term = f"%{search_term.strip()}%"
            func_filters.append(
                or_(
                    Funcionario.nome.ilike(term),
                    Funcionario.matricula.ilike(term)
                )
            )

        stmt_funcs = (
            select(Funcionario)
            .options(
                selectinload(Funcionario.cargo),
                selectinload(Funcionario.escala),
                selectinload(Funcionario.vinculo),
                selectinload(Funcionario.lotacoes).selectinload(FuncionarioLotacao.uorg),
                selectinload(Funcionario.lotacoes).selectinload(FuncionarioLotacao.posto),
                selectinload(Funcionario.ferias)
            )
            .order_by(Funcionario.nome)
        )
        if func_filters:
            stmt_funcs = stmt_funcs.where(and_(*func_filters))

        result_funcs = await session.execute(stmt_funcs)
        funcionarios = result_funcs.scalars().all()

        if not funcionarios:
            return []

        all_func_ids = [f.id for f in funcionarios]

        # 3. Buscar todas as grades existentes para esses funcionários no mês/ano (todas as unidades para detectar turnos cruzados)
        stmt_grades = (
            select(Grade)
            .options(
                selectinload(Grade.dias).selectinload(GradeDia.escala),
                selectinload(Grade.uorg),
                selectinload(Grade.posto)
            )
            .where(
                and_(
                    Grade.funcionario_id.in_(all_func_ids),
                    Grade.mes == mes,
                    Grade.ano == ano
                )
            )
        )
        result_grades = await session.execute(stmt_grades)
        all_grades_list = result_grades.scalars().all()

        grades_by_func = {}
        for g in all_grades_list:
            grades_by_func.setdefault(g.funcionario_id, []).append(g)

        # 4. Montar a resposta matricial
        matrix_items = []
        for func_obj in funcionarios:
            func_grades = grades_by_func.get(func_obj.id, [])

            # Lotações ativas do funcionário no mês
            lotacoes_ativas = [
                lot for lot in func_obj.lotacoes
                if lot.data_inicio <= end_of_month and (lot.data_fim is None or lot.data_fim >= start_of_month)
            ]
            has_multiple_lotacoes = len(lotacoes_ativas) > 1

            # Determinar a lotação atual com base nos filtros
            if posto_id and target_uorg_ids:
                lotacao_atual = next((l for l in lotacoes_ativas if l.posto_id == posto_id and l.uorg_id in target_uorg_ids), None)
            elif posto_id:
                lotacao_atual = next((l for l in lotacoes_ativas if l.posto_id == posto_id), None)
            elif target_uorg_ids:
                lotacao_atual = next((l for l in lotacoes_ativas if l.uorg_id in target_uorg_ids), None)
            else:
                lotacao_atual = lotacoes_ativas[0] if lotacoes_ativas else None

            # Regra DIVGP / Consulta Pública: quando restrito a publicadas, considera apenas grades com status 'Publicada'
            if apenas_publicadas:
                func_grades = [g for g in func_grades if g.status == "Publicada"]

            # Determinar a grade atual e outras grades (considerando o posto de serviço da lotação atual)
            posto_referencia = posto_id if posto_id is not None else (lotacao_atual.posto_id if lotacao_atual else None)
            if target_uorg_ids:
                if posto_id:
                    grade_atual = next((g for g in func_grades if g.uorg_id in target_uorg_ids and g.posto_id == posto_id), None)
                    if not grade_atual:
                        # Fallback apenas para grade legada na mesma unidade que ainda esteja com posto_id == None
                        grade_atual = next((g for g in func_grades if g.uorg_id in target_uorg_ids and g.posto_id is None), None)
                else:
                    if posto_referencia:
                        grade_atual = next((g for g in func_grades if g.uorg_id in target_uorg_ids and g.posto_id == posto_referencia), None)
                    else:
                        grade_atual = None
                    if not grade_atual:
                        grade_atual = next((g for g in func_grades if g.uorg_id in target_uorg_ids), None)
                outras_grades = [g for g in func_grades if g.id != (grade_atual.id if grade_atual else None)]
            else:
                if posto_id:
                    grade_atual = next((g for g in func_grades if g.posto_id == posto_id), None)
                elif posto_referencia:
                    grade_atual = next((g for g in func_grades if g.posto_id == posto_referencia), None) or (func_grades[0] if func_grades else None)
                else:
                    grade_atual = func_grades[0] if func_grades else None
                outras_grades = [g for g in func_grades if g.id != (grade_atual.id if grade_atual else None)]

            # Regra DIVGP: Se visualização restrita a publicadas, apenas grades com status 'Publicada' são exibidas
            if apenas_publicadas:
                if grade_atual and grade_atual.status != "Publicada":
                    grade_atual = None
                outras_grades = [g for g in outras_grades if g.status == "Publicada"]

            # Filtro por status
            status_atual = grade_atual.status if grade_atual else "Pendente"
            if status_filter and status_filter != "Todos":
                if status_filter == "Pendente" and grade_atual is not None:
                    continue
                elif status_filter != "Pendente" and (not grade_atual or not GradeProvider.status_corresponde(grade_atual.status, status_filter)):
                    continue

            # Filtro por posto (aplicar no resultado final para garantir correspondência exata se houver)
            if posto_id:
                grade_posto = grade_atual.posto_id if grade_atual else None
                lot_posto = lotacao_atual.posto_id if lotacao_atual else None
                # Se nem a grade atual nem a lotação correspondem ao posto_id, verificar se possui em alguma lotação ativa
                has_posto = (grade_posto == posto_id or lot_posto == posto_id or any(l.posto_id == posto_id for l in lotacoes_ativas))
                if not has_posto:
                    continue

            # Identificação de Colaborador Diarista (ex: 5x2, 40h/30h, não apenas assistencial, sem plantão 12x36)
            escala_sigla = (func_obj.escala.sigla.upper() if func_obj.escala and func_obj.escala.sigla else "")
            escala_codigo = (func_obj.escala.codigo.upper() if func_obj.escala and func_obj.escala.codigo else "")
            is_diarista = (
                (func_obj.escala and not func_obj.escala.apenas_assistenciais and escala_sigla not in GradeProvider.TURNOS_PLANTONISTA_MAP)
                or any(term in escala_sigla for term in ["DIARISTA", "5X2", "ADM", "SEG-SEX", "40H", "30H", "20H"])
                or ("DIARISTA" in escala_codigo)
            )

            # Férias ativas no mês
            ferias_no_mes = [
                feria for feria in func_obj.ferias
                if feria.data_inicio <= end_of_month and feria.data_fim >= start_of_month
            ]

            lotacoes_info = [
                {
                    "unidade_id": l.uorg_id,
                    "unidade_nome": l.uorg.nome if l.uorg else "Unidade",
                    "posto_id": l.posto_id,
                    "posto_nome": l.posto.nome if l.posto else "Geral",
                    "is_atual": (l.uorg_id in target_uorg_ids) if target_uorg_ids else False
                }
                for l in lotacoes_ativas
            ]

            posto_nome = lotacao_atual.posto.nome if lotacao_atual and lotacao_atual.posto else "Geral"
            resolved_posto_id = lotacao_atual.posto_id if lotacao_atual else (grade_atual.posto_id if grade_atual else None)

            # Se o colaborador possui férias cadastradas no mês e ainda não tem registro de Grade na unidade atual,
            # materializa automaticamente a Grade em status 'Rascunho' com os dias de férias ('FE') para permitir o fluxo de aprovação/DIVGP
            if ferias_no_mes and grade_atual is None and not apenas_publicadas:
                target_u_id = lotacao_atual.uorg_id if lotacao_atual else (unidade_id if unidade_id else None)
                if target_u_id:
                    existing_ferias_grade = next(
                        (
                            g for g in func_grades
                            if g.uorg_id == target_u_id
                            and (resolved_posto_id is None or g.posto_id == resolved_posto_id or g.posto_id is None)
                        ),
                        None
                    )
                    if not existing_ferias_grade:
                        nova_grade_ferias = Grade(
                            funcionario_id=func_obj.id,
                            uorg_id=target_u_id,
                            posto_id=resolved_posto_id,
                            mes=mes,
                            ano=ano,
                            status="Rascunho",
                            observacao="Férias registradas no período",
                            login="sistema"
                        )
                        for d_num in range(1, last_day + 1):
                            d_dt = date(ano, mes, d_num)
                            if any(f.data_inicio <= d_dt <= f.data_fim for f in ferias_no_mes):
                                if d_dt.weekday() != 6:
                                    nova_grade_ferias.dias.append(
                                        GradeDia(dia=d_num, legenda_sigla="FE", descricao="Férias")
                                    )
                            elif d_num in feriados_oficiais_dias and d_dt.weekday() < 5:
                                nova_grade_ferias.dias.append(
                                    GradeDia(dia=d_num, legenda_sigla="FR", descricao=f"Feriado: {feriados_map[d_num]}")
                                )
                        session.add(nova_grade_ferias)
                        await session.commit()
                        grade_atual = await GradeProvider.get_by_id(session, nova_grade_ferias.id)
                        func_grades.append(grade_atual)
                        status_atual = grade_atual.status
                    else:
                        grade_atual = existing_ferias_grade
                        status_atual = grade_atual.status

            # 4.1 Se já existe grade_atual (e não está bloqueada/Publicada) e há férias cadastradas na Fonte Única para este mês,
            # garante que os dias de férias (exceto domingos) reflitam automaticamente 'FE' na grade
            if ferias_no_mes and grade_atual is not None and grade_atual.status != "Publicada" and not apenas_publicadas:
                dias_existentes_map = {d.dia: d for d in grade_atual.dias}
                precisou_sincronizar_fe = False
                for d_num in range(1, last_day + 1):
                    d_dt = date(ano, mes, d_num)
                    if any(f.data_inicio <= d_dt <= f.data_fim for f in ferias_no_mes):
                        dia_obj = dias_existentes_map.get(d_num)
                        if d_dt.weekday() == 6:
                            # Não colocar FE no domingo; remove marcação FE legada se existir
                            if dia_obj and (dia_obj.legenda_sigla or "").strip().upper() in ("FE", "FERIAS", "FÉRIAS"):
                                await session.delete(dia_obj)
                                precisou_sincronizar_fe = True
                            continue
                        if not dia_obj:
                            novo_fe = GradeDia(grade_id=grade_atual.id, dia=d_num, escala_id=None, legenda_sigla="FE", descricao="Férias")
                            session.add(novo_fe)
                            precisou_sincronizar_fe = True
                        elif (dia_obj.legenda_sigla or "").strip().upper() != "FE":
                            dia_obj.legenda_sigla = "FE"
                            dia_obj.escala_id = None
                            dia_obj.descricao = "Férias"
                            precisou_sincronizar_fe = True
                if precisou_sincronizar_fe:
                    await session.commit()
                    grade_atual = await GradeProvider.get_by_id(session, grade_atual.id)

            ferias_periodos_info = [
                {
                    "id": f.id,
                    "data_inicio": f.data_inicio.isoformat(),
                    "data_fim": f.data_fim.isoformat(),
                    "origem_dados": getattr(f, "origem_dados", None) or "CADASTRO_DIVGP",
                    "lote_importacao": getattr(f, "lote_importacao", None),
                    "observacao": getattr(f, "observacao", None),
                    "login": f.login,
                    "data_alteracao": f.data_alteracao.isoformat() if f.data_alteracao else None
                }
                for f in ferias_no_mes
            ]

            # Dias da grade atual
            dias_map_atual = {d.dia: d for d in grade_atual.dias} if grade_atual else {}

            # Cálculo de Carga Horária Semanal, Vínculo e Horas Diarista do Colaborador
            carga_horaria_semanal = getattr(func_obj, "carga_horaria", None) or (func_obj.cargo.carga_horaria if hasattr(func_obj.cargo, 'carga_horaria') else 40)
            vinculo_nome = func_obj.vinculo.nome if getattr(func_obj, "vinculo", None) else None
            regime_regra = GradeProvider.obter_regime_regra_mensal(carga_horaria_semanal, vinculo_nome)
            is_regime_24h = (regime_regra == "ASSISTENCIAL_24H")
            todas_siglas_func = [d.legenda_sigla for d in (grade_atual.dias if grade_atual else []) if d.legenda_sigla]
            for og in outras_grades:
                todas_siglas_func.extend([od.legenda_sigla for od in og.dias if od.legenda_sigla])
            if ferias_no_mes and "FE" not in todas_siglas_func:
                todas_siglas_func.append("FE")

            if regime_regra is not None:
                horas_diarista = 0.0
                is_diarista = False
            else:
                horas_diarista = GradeProvider.obter_horas_diarista_colaborador(
                    siglas=todas_siglas_func,
                    escala_padrao=escala_sigla,
                    carga_horaria_semanal=carga_horaria_semanal
                )
                if horas_diarista > 0:
                    is_diarista = True
                elif any((s or "").strip().upper() in GradeProvider.TURNOS_PLANTONISTA_MAP for s in todas_siglas_func):
                    is_diarista = False
                elif is_diarista:
                    horas_diarista = round(carga_horaria_semanal / 5.0, 1)

            if regime_regra == "ASSISTENCIAL_24H":
                horas_ferias_padrao = 4.0
            elif regime_regra in ("EBSERH_6H_SEG_SAB", "RJU_6H_SEG_SEX"):
                horas_ferias_padrao = 6.0
            else:
                horas_ferias_padrao = (
                    horas_diarista if horas_diarista > 0 else round(carga_horaria_semanal / 5.0, 1)
                )
            horas_abono_padrao = GradeProvider.obter_horas_abono_colaborador(
                siglas=todas_siglas_func,
                escala_padrao=escala_sigla,
                carga_horaria_semanal=carga_horaria_semanal,
                horas_diarista=horas_diarista
            )

            # Dias das outras unidades/postos (suporta 2 ou mais locais no mesmo dia para médicos/colaboradores com múltiplas lotações)
            dias_map_outras_list: Dict[int, List[Dict[str, Any]]] = {}
            for og in outras_grades:
                u_nome_og = og.uorg.nome if (og.uorg and og.uorg.nome) else f"Unidade #{og.uorg_id}"
                p_nome_og = og.posto.nome if (og.posto and og.posto.nome) else None
                if p_nome_og and p_nome_og.strip().lower() != u_nome_og.strip().lower():
                    local_label = f"{u_nome_og} (Posto: {p_nome_og})"
                    short_local = p_nome_og
                else:
                    local_label = p_nome_og or u_nome_og or "Outro Posto/Unidade"
                    short_local = local_label

                for od in og.dias:
                    if od.legenda_sigla:
                        dias_map_outras_list.setdefault(od.dia, []).append({
                            "sigla": od.legenda_sigla,
                            "escala": od.escala,
                            "uorg_id": og.uorg_id,
                            "posto_id": og.posto_id,
                            "unidade_nome": local_label,
                            "posto_nome": short_local,
                            "descricao": od.descricao
                        })

            # Ordenar as alocações de cada dia em outras unidades priorizando turnos efetivos de trabalho sobre marcações de folga/feriado
            dias_map_outras: Dict[int, Dict[str, Any]] = {}
            for d_key, lista_og in dias_map_outras_list.items():
                efetivos = [
                    x for x in lista_og
                    if (x["sigla"] or "").strip().upper() not in ("FR", "FD", "FD0", "FER", "FERIADO", "F", "FOLGA", "RC", "RECESSO", "FE", "FERIAS", "FÉRIAS")
                ]
                lista_filtrada = efetivos if efetivos else lista_og
                dias_map_outras_list[d_key] = lista_filtrada
                dias_map_outras[d_key] = lista_filtrada[0]

            unidade_atual_nome = (
                grade_atual.uorg.nome if (grade_atual and grade_atual.uorg and grade_atual.uorg.nome)
                else (lotacao_atual.uorg.nome if (lotacao_atual and lotacao_atual.uorg and lotacao_atual.uorg.nome) else "Unidade Atual")
            )
            local_atual_label = (
                f"{unidade_atual_nome} (Posto: {posto_nome})"
                if (posto_nome and posto_nome != "Geral" and posto_nome.strip().lower() != unidade_atual_nome.strip().lower())
                else unidade_atual_nome
            )

            dias_list = []
            for dia_num in range(1, last_day + 1):
                dia_date = date(ano, mes, dia_num)
                is_domingo = (dia_date.weekday() == 6)
                is_ferias_periodo = any(f.data_inicio <= dia_date <= f.data_fim for f in ferias_no_mes)
                # Não colocar FE no domingo durante período de férias
                is_ferias = is_ferias_periodo and (not is_domingo)
                feriado_nome = feriados_map.get(dia_num)
                is_feriado = (feriado_nome is not None)
                is_feriado_oficial_dia = (dia_num in feriados_oficiais_dias)
                is_dia_util_semana = (dia_date.weekday() < 5)
                if regime_regra == "ASSISTENCIAL_24H":
                    horas_ferias_dia = 4.0 if (dia_date.weekday() < 6 and not is_feriado_oficial_dia) else 0.0
                elif regime_regra == "EBSERH_6H_SEG_SAB":
                    horas_ferias_dia = 6.0 if (dia_date.weekday() < 6 and not is_feriado_oficial_dia) else 0.0
                elif regime_regra == "RJU_6H_SEG_SEX":
                    horas_ferias_dia = 6.0 if (dia_date.weekday() < 5 and not is_feriado_oficial_dia) else 0.0
                else:
                    horas_ferias_dia = horas_ferias_padrao if is_dia_util_semana else 0.0

                outras_lista_dia = dias_map_outras_list.get(dia_num, [])
                outra_info = dias_map_outras.get(dia_num)
                outra_unidade_sigla = outra_info["sigla"] if outra_info else None
                outra_unidade_nome = outra_info["unidade_nome"] if outra_info else None

                dia_item = dias_map_atual.get(dia_num)
                if is_ferias:
                    sigla = "FE"
                    escala_id = None
                    descricao = "Férias"
                elif is_ferias_periodo and is_domingo:
                    # Domingo durante período de férias: não exibir 'FE' nem turnos
                    sigla = None
                    escala_id = None
                    descricao = None
                elif dia_item:
                    raw_sigla = dia_item.legenda_sigla
                    if raw_sigla and (raw_sigla.strip().upper() == "AB" or raw_sigla.strip().upper().startswith("AB")):
                        sigla = "ABONO"
                    else:
                        sigla = raw_sigla
                    escala_id = dia_item.escala_id
                    descricao = dia_item.descricao or ("Abono" if sigla == "ABONO" else (f"Feriado: {feriado_nome}" if is_feriado else None))
                elif outra_unidade_sigla is not None:
                    sigla = None
                    escala_id = None
                    descricao = None
                elif is_diarista and horas_diarista > 0 and is_feriado_oficial_dia and dia_date.weekday() < 5 and (grade_atual is not None or len(outras_grades) > 0 or len(ferias_no_mes) > 0):
                    # Para colaborador diarista, apenas feriado oficial em dia útil (seg-sex) exibe marcação automática de FR (ignora Ponto Facultativo)
                    sigla = "FR"
                    escala_id = None
                    descricao = f"Feriado: {feriado_nome}"
                else:
                    sigla = None
                    escala_id = None
                    descricao = f"Feriado: {feriado_nome}" if is_feriado else None

                # Se na unidade atual está apenas como FR/FD0 mas no outro posto o colaborador trabalhou num turno efetivo (plantonista ou diarista)
                if (
                    sigla and sigla.strip().upper() in ("FR", "FD0")
                    and outra_unidade_sigla
                    and outra_unidade_sigla.strip().upper() not in ("FR", "FD", "FD0", "FER", "FERIADO", "F", "FE")
                ):
                    sigla = None
                    escala_id = None

                is_outra_unidade = (sigla is None and len(outras_lista_dia) > 0)

                horas = GradeProvider.calcular_horas_turno(
                    sigla,
                    dia_item.escala if dia_item else None,
                    horas_diarista=horas_diarista,
                    horas_ferias_dia=horas_ferias_dia,
                    is_dia_util_semana=is_dia_util_semana,
                    horas_abono_dia=horas_abono_padrao
                )

                outras_alocacoes_payload: List[Dict[str, Any]] = []
                todas_alocacoes_dia: List[Dict[str, Any]] = []
                if sigla and sigla.strip().upper() not in ("FR", "FD", "FD0", "FER", "FERIADO"):
                    todas_alocacoes_dia.append({
                        "sigla": sigla,
                        "uorg_id": grade_atual.uorg_id if grade_atual else (lotacao_atual.uorg_id if lotacao_atual else unidade_id),
                        "posto_id": resolved_posto_id,
                        "local_nome": local_atual_label,
                        "posto_nome": posto_nome,
                        "horas": horas,
                        "is_atual": True
                    })

                horas_outras_dia = 0.0
                if not is_ferias_periodo:
                    for o_entry in outras_lista_dia:
                        o_sig = o_entry["sigla"]
                        # Não somar férias duplicadas de outro posto quando já contabilizadas ou em dia de férias
                        if o_sig and o_sig.strip().upper() in ("FE", "FERIAS", "FÉRIAS"):
                            continue
                        h_o = GradeProvider.calcular_horas_turno(
                            o_sig,
                            o_entry.get("escala"),
                            horas_diarista=horas_diarista,
                            horas_ferias_dia=horas_ferias_dia,
                            is_dia_util_semana=is_dia_util_semana,
                            horas_abono_dia=horas_abono_padrao
                        )
                        horas_outras_dia += h_o
                        item_outra = {
                            "sigla": o_sig,
                            "uorg_id": o_entry["uorg_id"],
                            "posto_id": o_entry["posto_id"],
                            "unidade_nome": o_entry["unidade_nome"],
                            "posto_nome": o_entry["posto_nome"],
                            "horas": h_o,
                            "descricao": o_entry.get("descricao"),
                            "is_atual": False
                        }
                        outras_alocacoes_payload.append(item_outra)
                        todas_alocacoes_dia.append({
                            "sigla": o_sig,
                            "uorg_id": o_entry["uorg_id"],
                            "posto_id": o_entry["posto_id"],
                            "local_nome": o_entry["unidade_nome"],
                            "posto_nome": o_entry["posto_nome"],
                            "horas": h_o,
                            "is_atual": False
                        })

                if len(todas_alocacoes_dia) > 1:
                    resumo_locais = " + ".join(f"{al['sigla']} em {al['local_nome']}" for al in todas_alocacoes_dia)
                    descricao = f"Múltiplas alocações no dia ({len(todas_alocacoes_dia)} locais): {resumo_locais}"
                elif is_outra_unidade and len(outras_alocacoes_payload) == 1:
                    descricao = f"Alocado em {outra_unidade_nome} ({outra_unidade_sigla})"

                dias_list.append({
                    "dia": dia_num,
                    "sigla": sigla,
                    "escala_id": escala_id,
                    "descricao": descricao,
                    "horas": horas,
                    "horas_outras": round(horas_outras_dia, 1),
                    "is_ferias": is_ferias,
                    "is_feriado": is_feriado,
                    "feriado_nome": feriado_nome,
                    "outra_unidade_sigla": outra_unidade_sigla,
                    "outra_unidade_nome": outra_unidade_nome,
                    "is_outra_unidade": is_outra_unidade,
                    "outras_alocacoes": outras_alocacoes_payload,
                    "todas_alocacoes_dia": todas_alocacoes_dia
                })

            # Cálculo de Carga Horária Mensal:
            # Para diarista, como feriados e férias em dias de semana (seg-sex) são contabilizados nas horas,
            # todos os dias de seg-sex do mês entram em dias_uteis_no_mes.
            dias_uteis_no_mes = sum(
                1 for d_item in dias_list
                if date(ano, mes, d_item["dia"]).weekday() < 5
                and (
                    is_diarista
                    or d_item["dia"] not in feriados_map
                    or d_item["horas"] > 0
                    or d_item.get("horas_outras", 0) > 0
                )
            )
            carga_horaria_sugerida = GradeProvider.calcular_teto_mensal(
                carga_horaria_semanal=carga_horaria_semanal,
                total_dias_mes=last_day,
                dias_uteis=dias_uteis_no_mes,
                is_diarista=is_diarista,
                dias_computaveis_24h=dias_computaveis_24h,
                vinculo_nome=vinculo_nome,
                dias_seg_sex_sem_feriados=dias_seg_sex_sem_feriados
            )
            carga_informada_grade = (
                round(float(grade_atual.carga_horaria_informada), 1)
                if (grade_atual and grade_atual.carga_horaria_informada is not None and grade_atual.carga_horaria_informada > 0)
                else None
            )
            carga_horaria_mensal_teto = carga_informada_grade if carga_informada_grade is not None else 0.0

            total_horas_unidade = sum(d["horas"] for d in dias_list)
            total_horas_outras = sum(d.get("horas_outras", 0.0) for d in dias_list)
            total_horas_escaladas = round(total_horas_unidade + total_horas_outras, 1)

            # Comparação exclusivamente entre Carga Horária Calculada (soma dos dias) e Carga Horária Informada
            if carga_informada_grade is not None:
                ultrapassou_ch = (total_horas_escaladas > carga_informada_grade)
                horas_excedentes = max(0.0, round(total_horas_escaladas - carga_informada_grade, 1))
                saldo_ch = round(carga_informada_grade - total_horas_escaladas, 1)
                incompleta_ch = (saldo_ch > 0)
            else:
                ultrapassou_ch = False
                horas_excedentes = 0.0
                saldo_ch = 0.0
                incompleta_ch = False
            tem_justificativa = bool(grade_atual and grade_atual.observacao and len(grade_atual.observacao.strip()) >= 3)
            tem_inconsistencia = bool(grade_atual is not None and (ultrapassou_ch or incompleta_ch))
            if ultrapassou_ch:
                tipo_inconsistencia = "EXCEDENTE"
            elif incompleta_ch and grade_atual is not None:
                tipo_inconsistencia = "DEFICIT"
            else:
                tipo_inconsistencia = None

            # Contagem de dias preenchidos e detecção de alertas/inconsistências (5.2)
            dias_preenchidos_count = sum(
                1 for d_item in dias_list
                if d_item.get("sigla") or d_item.get("is_ferias") or d_item.get("is_outra_unidade")
            )
            dias_sem_lancamento_count = max(0, last_day - dias_preenchidos_count)
            escala_incompleta_dias = bool(
                grade_atual is not None
                and dias_preenchidos_count > 0
                and (
                    (is_diarista and sum(
                        1 for d_item in dias_list
                        if date(ano, mes, d_item["dia"]).weekday() < 5
                        and not (d_item.get("sigla") or d_item.get("is_ferias") or d_item.get("is_outra_unidade"))
                    ) > 0)
                    or (not is_diarista and incompleta_ch)
                )
            )

            if carga_informada_grade is not None:
                if ultrapassou_ch:
                    detalhamento_carga_horaria = (
                        f"Carga calculada: {total_horas_escaladas:.1f}h | Informada: {carga_informada_grade:.1f}h "
                        f"• Excedente de +{horas_excedentes:.1f}h"
                    )
                elif incompleta_ch:
                    just_status = f"Justificado ({grade_atual.observacao.strip()})" if (tem_justificativa and grade_atual and grade_atual.observacao) else "Sem justificativa registrada"
                    detalhamento_carga_horaria = (
                        f"Carga calculada: {total_horas_escaladas:.1f}h | Informada: {carga_informada_grade:.1f}h "
                        f"• Déficit de -{saldo_ch:.1f}h • {just_status}"
                    )
                else:
                    detalhamento_carga_horaria = (
                        f"Carga calculada: {total_horas_escaladas:.1f}h | Informada: {carga_informada_grade:.1f}h • Compatível"
                    )
            else:
                detalhamento_carga_horaria = (
                    f"Carga calculada: {total_horas_escaladas:.1f}h | Carga horária informada não preenchida"
                )

            alertas_inconsistencias: List[Dict[str, Any]] = []
            if len(ferias_no_mes) > 0:
                per_txt = ", ".join(f"{f.data_inicio.strftime('%d/%m/%Y')} a {f.data_fim.strftime('%d/%m/%Y')}" for f in ferias_no_mes)
                alertas_inconsistencias.append({
                    "codigo": "COLABORADOR_FERIAS",
                    "severidade": "INFO",
                    "comportamento": "IMPEDIR_LANCAMENTO",
                    "mensagem": f"Colaborador em férias ({per_txt}): lançamentos de plantão bloqueados nos dias de férias.",
                    "detalhe": per_txt
                })
            if ultrapassou_ch and grade_atual is not None:
                alertas_inconsistencias.append({
                    "codigo": "CARGA_HORARIA_EXCEDIDA",
                    "severidade": "ERRO",
                    "comportamento": "ALERTAR_OU_IMPEDIR",
                    "mensagem": f"Carga horária excedida em +{horas_excedentes:.1f}h ({total_horas_escaladas:.1f}h / {carga_horaria_mensal_teto:.1f}h).",
                    "detalhe": detalhamento_carga_horaria
                })
            if incompleta_ch and grade_atual is not None:
                alertas_inconsistencias.append({
                    "codigo": "CARGA_HORARIA_INSUFICIENTE",
                    "severidade": "AVISO" if tem_justificativa else "ERRO",
                    "comportamento": "ALERTAR",
                    "mensagem": f"Carga horária insuficiente: faltam {saldo_ch:.1f}h para atingir {carga_horaria_mensal_teto:.1f}h.",
                    "detalhe": detalhamento_carga_horaria
                })
            if escala_incompleta_dias:
                alertas_inconsistencias.append({
                    "codigo": "ESCALA_INCOMPLETA",
                    "severidade": "AVISO",
                    "comportamento": "ALERTAR_ANTES_ENVIO",
                    "mensagem": f"Escala incompleta: {dias_preenchidos_count} de {last_day} dias possuem lançamento.",
                    "detalhe": f"{dias_sem_lancamento_count} dia(s) do mês sem turno ou folga informada."
                })

            # Detectar eventual duplicidade no mesmo dia entre a grade atual e outra unidade
            for d_item in dias_list:
                s_at = (d_item.get("sigla") or "").strip().upper()
                s_ou = (d_item.get("outra_unidade_sigla") or "").strip().upper()
                if (
                    s_at and s_ou
                    and s_at not in ("F", "FOLGA", "RC", "RECESSO", "FR", "FD", "FD0", "FER", "FERIADO", "FE", "FERIAS", "FÉRIAS")
                    and s_ou not in ("F", "FOLGA", "RC", "RECESSO", "FR", "FD", "FD0", "FER", "FERIADO", "FE", "FERIAS", "FÉRIAS")
                    and s_at == s_ou
                ):
                    alertas_inconsistencias.append({
                        "codigo": "DUPLICIDADE_MESMO_DIA",
                        "severidade": "ERRO",
                        "comportamento": "IMPEDIR_OU_ALERTAR",
                        "mensagem": f"Duplicidade no dia {d_item['dia']:02d}: turno '{s_at}' duplicado com '{d_item.get('outra_unidade_nome')}'.",
                        "detalhe": f"Dia {d_item['dia']:02d}/{mes:02d}/{ano}"
                    })

            matrix_items.append({
                "funcionario_id": func_obj.id,
                "matricula": func_obj.matricula,
                "nome": func_obj.nome,
                "cargo": func_obj.cargo.nome if func_obj.cargo else "-",
                "cargo_id": func_obj.cargo_id,
                "unidade_id": grade_atual.uorg_id if grade_atual else (lotacao_atual.uorg_id if lotacao_atual else None),
                "uorg_id": grade_atual.uorg_id if grade_atual else (lotacao_atual.uorg_id if lotacao_atual else None),
                "posto_id": resolved_posto_id,
                "escala_padrao": func_obj.escala.sigla if func_obj.escala else "-",
                "escala_codigo": func_obj.escala.codigo if (func_obj.escala and func_obj.escala.codigo) else (func_obj.escala.sigla if func_obj.escala else "-"),
                "posto_nome": posto_nome,
                "carga_horaria_total": carga_horaria_semanal,
                "carga_horaria_semanal": carga_horaria_semanal,
                "vinculo": vinculo_nome,
                "carga_horaria_sugerida": carga_horaria_sugerida,
                "carga_horaria_informada": grade_atual.carga_horaria_informada if grade_atual else None,
                "carga_horaria_mensal_teto": carga_horaria_mensal_teto,
                "total_horas_escaladas": total_horas_escaladas,
                "total_horas_unidade": total_horas_unidade,
                "horas_excedentes": horas_excedentes,
                "saldo_horas": saldo_ch,
                "ultrapassou_carga_horaria": ultrapassou_ch,
                "incompleta_carga_horaria": incompleta_ch,
                "tem_inconsistencia": tem_inconsistencia,
                "tipo_inconsistencia": tipo_inconsistencia,
                "tem_justificativa": tem_justificativa,
                "dias_preenchidos_count": dias_preenchidos_count,
                "total_dias_mes": last_day,
                "dias_sem_lancamento_count": dias_sem_lancamento_count,
                "escala_incompleta_dias": escala_incompleta_dias,
                "detalhamento_carga_horaria": detalhamento_carga_horaria,
                "alertas_inconsistencias": alertas_inconsistencias,
                "has_multiple_lotacoes": has_multiple_lotacoes,
                "total_lotacoes": len(lotacoes_ativas),
                "lotacoes_info": lotacoes_info,
                "is_ferias_mes": len(ferias_no_mes) > 0,
                "ferias_periodos": ferias_periodos_info,
                "is_diarista": is_diarista,
                "grade_id": grade_atual.id if grade_atual else None,
                "grade_status": status_atual,
                "is_bloqueada": (status_atual == "Publicada"),
                "observacao": grade_atual.observacao if grade_atual else None,
                "enviado_por": grade_atual.enviado_por if grade_atual else None,
                "data_envio": grade_atual.data_envio.isoformat() if (grade_atual and grade_atual.data_envio) else None,
                "revisado_por": grade_atual.revisado_por if grade_atual else None,
                "data_revisao": grade_atual.data_revisao.isoformat() if (grade_atual and grade_atual.data_revisao) else None,
                "aprovado_por": grade_atual.aprovado_por if grade_atual else None,
                "data_aprovacao": grade_atual.data_aprovacao.isoformat() if (grade_atual and grade_atual.data_aprovacao) else None,
                "publicado_por": grade_atual.publicado_por if grade_atual else None,
                "data_publicacao": grade_atual.data_publicacao.isoformat() if (grade_atual and grade_atual.data_publicacao) else None,
                "versao_publicada": (grade_atual.versao_publicada or 0) if grade_atual else 0,
                "devolvido_por": grade_atual.devolvido_por if grade_atual else None,
                "data_devolucao": grade_atual.data_devolucao.isoformat() if (grade_atual and grade_atual.data_devolucao) else None,
                "justificativa_devolucao": grade_atual.justificativa_devolucao if grade_atual else None,
                "dias": dias_list
            })
        # Ordenação padrão da matriz:
        # 1º: Quem possui dados de escala / plantões preenchidos no mês (1 vem antes de 0)
        # 2º: Cargo alfabético
        # 3º: Nome do colaborador dentro do cargo
        def _has_dados(item):
            if item.get("grade_id") and item.get("total_horas_escaladas", 0) > 0:
                return 1
            dias = item.get("dias") or []
            return 1 if any(d.get("sigla") or d.get("is_ferias") or d.get("is_outra_unidade") for d in dias) else 0

        matrix_items.sort(
            key=lambda x: (
                - _has_dados(x),
                (x.get("cargo") or "").lower(),
                (x.get("nome") or "").lower()
            )
        )

        return matrix_items

    @staticmethod
    async def enviar_superior(session: AsyncSession, id: int, login: str, observacao: Optional[str] = None) -> Optional[Grade]:
        """
        Encaminha/libera a grade para o superior imediato (UORG Pai).
        """
        grade = await GradeProvider.get_by_id(session, id)
        if not grade:
            return None
        agora = datetime.now()
        status_ant = grade.status
        grade.status = "Enviada_Superior"
        grade.login = login
        grade.enviado_por = login
        grade.data_envio = agora
        if observacao:
            grade.observacao = observacao
        await GradeProvider.registrar_movimentacao(
            session=session,
            grade=grade,
            status_anterior=status_ant,
            status_novo="Enviada_Superior",
            acao="ENVIO_REVISAO",
            usuario=login,
            justificativa=observacao or grade.observacao,
            data_hora=agora
        )
        await session.commit()
        return await GradeProvider.get_by_id(session, id)

    @staticmethod
    async def enviar_lote_superior(
        session: AsyncSession,
        unidade_id: Optional[int],
        mes: int,
        ano: int,
        login: str,
        justificativa_lote: Optional[str] = None,
        funcionario_ids: Optional[List[int]] = None,
        posto_ids: Optional[List[int]] = None,
        grade_ids: Optional[List[int]] = None
    ) -> int:
        """
        Encaminha em lote todas as grades filtradas (por grade_ids, unidade, posto ou colaboradores)
        para a chefia superior imediata (Aguardando revisão).
        Registra data/hora do envio, quem enviou e histórico de movimentação para cada escala do lote.
        """
        if grade_ids is None and unidade_id is not None:
            # Materializa eventuais colaboradores de férias sem grade antes do envio em lote
            await GradeProvider.get_matrix_data(
                session, unidade_id, mes, ano,
                posto_id=posto_ids[0] if (posto_ids and len(posto_ids) == 1) else None
            )
        agora = datetime.now()
        condicoes = [
            Grade.mes == mes,
            Grade.ano == ano,
            Grade.status.notin_(["Publicada", "Aguardando_DIVGP", "Em_Analise_DIVGP", "Aprovada"])
        ]
        if grade_ids is not None:
            if not grade_ids:
                return 0
            condicoes.append(Grade.id.in_(grade_ids))
        else:
            if unidade_id is not None:
                condicoes.append(Grade.uorg_id == unidade_id)
            if funcionario_ids is not None:
                if not funcionario_ids:
                    return 0
                condicoes.append(Grade.funcionario_id.in_(funcionario_ids))
            if posto_ids is not None:
                if not posto_ids:
                    return 0
                condicoes.append(Grade.posto_id.in_(posto_ids))
        stmt = select(Grade).where(and_(*condicoes))
        res = await session.execute(stmt)
        grades_lote = res.scalars().all()
        for g in grades_lote:
            status_ant = g.status
            g.status = "Enviada_Superior"
            g.login = login
            g.enviado_por = login
            g.data_envio = agora
            await GradeProvider.registrar_movimentacao(
                session=session,
                grade=g,
                status_anterior=status_ant,
                status_novo="Enviada_Superior",
                acao="ENVIO_LOTE_REVISAO",
                usuario=login,
                justificativa=justificativa_lote or "Envio em lote da unidade para revisão da chefia",
                data_hora=agora
            )
        await session.commit()
        return len(grades_lote)

    @staticmethod
    async def iniciar_revisao(session: AsyncSession, id: int, login: str, observacao: Optional[str] = None) -> Optional[Grade]:
        """
        Chefia da unidade inicia a revisão da escala ('Em_Revisao' — Em revisão).
        """
        grade = await GradeProvider.get_by_id(session, id)
        if not grade:
            return None
        agora = datetime.now()
        status_ant = grade.status
        grade.status = "Em_Revisao"
        grade.login = login
        grade.revisado_por = login
        grade.data_revisao = agora
        if observacao:
            grade.observacao = observacao
        await GradeProvider.registrar_movimentacao(
            session=session,
            grade=grade,
            status_anterior=status_ant,
            status_novo="Em_Revisao",
            acao="INICIO_REVISAO",
            usuario=login,
            justificativa=observacao or "Chefia da unidade iniciou a revisão da escala",
            data_hora=agora
        )
        await session.commit()
        return await GradeProvider.get_by_id(session, id)

    @staticmethod
    async def enviar_divgp(session: AsyncSession, id: int, login: str, observacao: Optional[str] = None) -> Optional[Grade]:
        """
        Chefia da unidade encaminha a escala para a DIVGP ('Aguardando_DIVGP' — Aguardando DIVGP).
        """
        grade = await GradeProvider.get_by_id(session, id)
        if not grade:
            return None
        agora = datetime.now()
        status_ant = grade.status
        grade.status = "Aguardando_DIVGP"
        grade.login = login
        grade.revisado_por = login
        grade.data_revisao = agora
        if not grade.enviado_por:
            grade.enviado_por = login
            grade.data_envio = agora
        if observacao:
            grade.observacao = observacao
        await GradeProvider.registrar_movimentacao(
            session=session,
            grade=grade,
            status_anterior=status_ant,
            status_novo="Aguardando_DIVGP",
            acao="ENVIO_DIVGP",
            usuario=login,
            justificativa=observacao or "Escala revisada pela chefia e encaminhada à DIVGP",
            data_hora=agora
        )
        await session.commit()
        return await GradeProvider.get_by_id(session, id)

    @staticmethod
    async def enviar_lote_divgp(
        session: AsyncSession,
        unidade_id: Optional[int],
        mes: int,
        ano: int,
        login: str,
        justificativa_lote: Optional[str] = None,
        funcionario_ids: Optional[List[int]] = None,
        grade_ids: Optional[List[int]] = None
    ) -> int:
        """
        Encaminha em lote as escalas filtradas (por grade_ids, unidade ou colaboradores)
        para a DIVGP ('Aguardando_DIVGP' — Aguardando DIVGP).
        Registra quem revisou/encaminhou, data e hora e histórico de movimentações.
        """
        if grade_ids is None and unidade_id is not None:
            await GradeProvider.get_matrix_data(session, unidade_id, mes, ano)
        agora = datetime.now()
        condicoes = [
            Grade.mes == mes,
            Grade.ano == ano,
            Grade.status.notin_(["Publicada", "Aguardando_DIVGP", "Em_Analise_DIVGP", "Aprovada"])
        ]
        if grade_ids is not None:
            if not grade_ids:
                return 0
            condicoes.append(Grade.id.in_(grade_ids))
        else:
            if unidade_id is not None:
                condicoes.append(Grade.uorg_id == unidade_id)
            if funcionario_ids is not None:
                if not funcionario_ids:
                    return 0
                condicoes.append(Grade.funcionario_id.in_(funcionario_ids))
        stmt = select(Grade).where(and_(*condicoes))
        res = await session.execute(stmt)
        grades_lote = res.scalars().all()
        for g in grades_lote:
            status_ant = g.status
            g.status = "Aguardando_DIVGP"
            g.login = login
            g.revisado_por = login
            g.data_revisao = agora
            if not g.enviado_por:
                g.enviado_por = login
                g.data_envio = agora
            await GradeProvider.registrar_movimentacao(
                session=session,
                grade=g,
                status_anterior=status_ant,
                status_novo="Aguardando_DIVGP",
                acao="ENVIO_LOTE_DIVGP",
                usuario=login,
                justificativa=justificativa_lote or "Lote revisado pela chefia da unidade e encaminhado à DIVGP",
                data_hora=agora
            )
        await session.commit()
        return len(grades_lote)

    @staticmethod
    async def iniciar_analise_divgp(session: AsyncSession, id: int, login: str, observacao: Optional[str] = None) -> Optional[Grade]:
        """
        DIVGP inicia a análise da escala ('Em_Analise_DIVGP' — Em análise DIVGP).
        """
        grade = await GradeProvider.get_by_id(session, id)
        if not grade:
            return None
        agora = datetime.now()
        status_ant = grade.status
        grade.status = "Em_Analise_DIVGP"
        grade.login = login
        if observacao:
            grade.observacao = observacao
        await GradeProvider.registrar_movimentacao(
            session=session,
            grade=grade,
            status_anterior=status_ant,
            status_novo="Em_Analise_DIVGP",
            acao="INICIO_ANALISE_DIVGP",
            usuario=login,
            justificativa=observacao or "DIVGP iniciou a análise da escala",
            data_hora=agora
        )
        await session.commit()
        return await GradeProvider.get_by_id(session, id)

    @staticmethod
    async def aprovar_grade(session: AsyncSession, id: int, login: str, observacao: Optional[str] = None) -> Optional[Grade]:
        """
        DIVGP aprova a escala para publicação ('Aprovada' — Aprovada para publicação).
        """
        grade = await GradeProvider.get_by_id(session, id)
        if not grade:
            return None
        agora = datetime.now()
        status_ant = grade.status
        grade.status = "Aprovada"
        grade.login = login
        grade.aprovado_por = login
        grade.data_aprovacao = agora
        if observacao:
            grade.observacao = observacao
        await GradeProvider.registrar_movimentacao(
            session=session,
            grade=grade,
            status_anterior=status_ant,
            status_novo="Aprovada",
            acao="APROVACAO",
            usuario=login,
            justificativa=observacao or "Escala aprovada para publicação",
            data_hora=agora
        )
        await session.commit()
        return await GradeProvider.get_by_id(session, id)

    @staticmethod
    async def devolver_grade(session: AsyncSession, id: int, login: str, motivo: Optional[str] = None) -> Optional[Grade]:
        """
        Devolve a grade encaminhada para ajustes pela chefia local, registrando justificativa e histórico.
        """
        grade = await GradeProvider.get_by_id(session, id)
        if not grade:
            return None
        agora = datetime.now()
        status_ant = grade.status
        grade.status = "Devolvida"
        grade.login = login
        grade.devolvido_por = login
        grade.data_devolucao = agora
        grade.justificativa_devolucao = motivo
        if motivo:
            grade.observacao = f"Devolvida por {login}: {motivo}"
        await GradeProvider.registrar_movimentacao(
            session=session,
            grade=grade,
            status_anterior=status_ant,
            status_novo="Devolvida",
            acao="DEVOLUCAO_CORRECAO",
            usuario=login,
            justificativa=motivo or "Devolvida para correção",
            data_hora=agora
        )
        await session.commit()
        return await GradeProvider.get_by_id(session, id)

    @staticmethod
    async def _criar_snapshot_versao_unidade(
        session: AsyncSession,
        unidade_id: int,
        mes: int,
        ano: int,
        login: str,
        motivo_republicacao: Optional[str] = None,
        data_hora: Optional[datetime] = None
    ) -> UnidadePublicacaoVersao:
        """
        Gera e persiste uma nova versão imutável de publicação da unidade (v1, v2, v3...),
        preservando o snapshot completo das escalas publicadas para fins de histórico.
        """
        agora = data_hora or datetime.now()

        # Obter nome da UORG e UORG Pai
        stmt_uorg = select(Uorg).options(selectinload(Uorg.uorg_pai)).where(Uorg.id == unidade_id)
        uorg_obj = (await session.execute(stmt_uorg)).scalars().first()
        uorg_nome = uorg_obj.nome if uorg_obj else f"Unidade #{unidade_id}"
        uorg_pai_nome = uorg_obj.uorg_pai.nome if (uorg_obj and uorg_obj.uorg_pai) else "Nível Raiz"

        # Verificar última versão publicada desta unidade no mês/ano
        stmt_max_ver = select(func.max(UnidadePublicacaoVersao.versao)).where(
            and_(
                UnidadePublicacaoVersao.uorg_id == unidade_id,
                UnidadePublicacaoVersao.mes == mes,
                UnidadePublicacaoVersao.ano == ano
            )
        )
        max_ver = (await session.execute(stmt_max_ver)).scalar() or 0
        nova_versao = int(max_ver) + 1
        is_repub = nova_versao > 1

        # Obter matriz atualizada da unidade para snapshot completo
        rows_matrix = await GradeProvider.get_matrix_data(
            session, unidade_id, mes, ano, incluir_subordinadas=False
        )
        escalas_snapshot = []
        for r in rows_matrix:
            if r.get("grade_id") and r.get("grade_status") == "Publicada":
                dias_alocados = [
                    {
                        "dia": d["dia"],
                        "sigla": d.get("sigla"),
                        "descricao": d.get("descricao"),
                        "horas": d.get("horas", 0.0),
                        "is_ferias": d.get("is_ferias", False)
                    }
                    for d in (r.get("dias") or [])
                    if d.get("sigla") or d.get("is_ferias")
                ]
                escalas_snapshot.append({
                    "grade_id": r["grade_id"],
                    "funcionario_id": r["funcionario_id"],
                    "matricula": r["matricula"],
                    "nome": r["nome"],
                    "cargo": r["cargo"],
                    "posto_nome": r.get("posto_nome", "Geral"),
                    "carga_horaria_semanal": r.get("carga_horaria_semanal", 40),
                    "carga_horaria_mensal_teto": r.get("carga_horaria_mensal_teto", 0),
                    "total_horas_escaladas": r.get("total_horas_escaladas", 0),
                    "status": r["grade_status"],
                    "observacao": r.get("observacao"),
                    "enviado_por": r.get("enviado_por"),
                    "revisado_por": r.get("revisado_por"),
                    "aprovado_por": r.get("aprovado_por"),
                    "publicado_por": login,
                    "versao": nova_versao,
                    "dias": dias_alocados
                })

        # Atualizar versao_publicada nas grades publicadas da unidade
        await session.execute(
            update(Grade)
            .where(
                and_(
                    Grade.uorg_id == unidade_id,
                    Grade.mes == mes,
                    Grade.ano == ano,
                    Grade.status == "Publicada"
                )
            )
            .values(versao_publicada=nova_versao)
        )

        snapshot_payload = {
            "uorg_id": unidade_id,
            "uorg_nome": uorg_nome,
            "uorg_pai_nome": uorg_pai_nome,
            "mes": mes,
            "ano": ano,
            "versao": nova_versao,
            "is_republicacao": is_repub,
            "publicado_por": login,
            "data_publicacao": agora.isoformat(),
            "motivo_republicacao": motivo_republicacao,
            "total_colaboradores_unidade": len(rows_matrix),
            "total_escalas_publicadas": len(escalas_snapshot),
            "escalas": escalas_snapshot
        }

        versao_entry = UnidadePublicacaoVersao(
            uorg_id=unidade_id,
            uorg_nome=uorg_nome,
            uorg_pai_nome=uorg_pai_nome,
            mes=mes,
            ano=ano,
            versao=nova_versao,
            is_republicacao=is_repub,
            total_colaboradores_unidade=len(rows_matrix),
            total_escalas_publicadas=len(escalas_snapshot),
            publicado_por=login,
            data_publicacao=agora,
            motivo_republicacao=motivo_republicacao,
            snapshot_json=json.dumps(snapshot_payload, ensure_ascii=False)
        )
        session.add(versao_entry)
        await session.flush()
        return versao_entry

    @staticmethod
    async def get_versoes_publicadas_unidade(
        session: AsyncSession,
        unidade_id: int,
        mes: int,
        ano: int
    ) -> List[Dict[str, Any]]:
        """
        Retorna o histórico de todas as versões publicadas de uma unidade no mês/ano,
        do mais recente para o mais antigo, incluindo as escalas preservadas em cada versão.
        """
        stmt = (
            select(UnidadePublicacaoVersao)
            .where(
                and_(
                    UnidadePublicacaoVersao.uorg_id == unidade_id,
                    UnidadePublicacaoVersao.mes == mes,
                    UnidadePublicacaoVersao.ano == ano
                )
            )
            .order_by(UnidadePublicacaoVersao.versao.desc(), UnidadePublicacaoVersao.id.desc())
        )
        res = await session.execute(stmt)
        versoes = res.scalars().all()
        resultado = []
        for v in versoes:
            try:
                snap = json.loads(v.snapshot_json) if v.snapshot_json else {}
            except Exception:
                snap = {}
            resultado.append({
                "id": v.id,
                "uorg_id": v.uorg_id,
                "uorg_nome": v.uorg_nome,
                "uorg_pai_nome": v.uorg_pai_nome,
                "mes": v.mes,
                "ano": v.ano,
                "versao": v.versao,
                "is_republicacao": bool(v.is_republicacao),
                "total_colaboradores_unidade": v.total_colaboradores_unidade,
                "total_escalas_publicadas": v.total_escalas_publicadas,
                "publicado_por": v.publicado_por,
                "data_publicacao": v.data_publicacao.isoformat() if v.data_publicacao else None,
                "motivo_republicacao": v.motivo_republicacao,
                "escalas": snap.get("escalas", [])
            })
        return resultado

    @staticmethod
    async def get_versao_publicada_by_id(
        session: AsyncSession,
        versao_id: int
    ) -> Optional[Dict[str, Any]]:
        stmt = select(UnidadePublicacaoVersao).where(UnidadePublicacaoVersao.id == versao_id)
        v = (await session.execute(stmt)).scalars().first()
        if not v:
            return None
        try:
            snap = json.loads(v.snapshot_json) if v.snapshot_json else {}
        except Exception:
            snap = {}
        return {
            "id": v.id,
            "uorg_id": v.uorg_id,
            "uorg_nome": v.uorg_nome,
            "uorg_pai_nome": v.uorg_pai_nome,
            "mes": v.mes,
            "ano": v.ano,
            "versao": v.versao,
            "is_republicacao": bool(v.is_republicacao),
            "total_colaboradores_unidade": v.total_colaboradores_unidade,
            "total_escalas_publicadas": v.total_escalas_publicadas,
            "publicado_por": v.publicado_por,
            "data_publicacao": v.data_publicacao.isoformat() if v.data_publicacao else None,
            "motivo_republicacao": v.motivo_republicacao,
            "escalas": snap.get("escalas", [])
        }

    @staticmethod
    async def reabrir_unidade_para_correcao(
        session: AsyncSession,
        unidade_id: int,
        mes: int,
        ano: int,
        login: str,
        motivo: Optional[str] = None
    ) -> int:
        """
        Reabre as escalas publicadas de uma unidade para permitir correção e posterior republicação,
        preservando integralmente a versão publicada anterior no histórico (unidade_publicacao_versoes).
        """
        agora = datetime.now()
        stmt = select(Grade).where(
            and_(
                Grade.uorg_id == unidade_id,
                Grade.mes == mes,
                Grade.ano == ano,
                Grade.status == "Publicada"
            )
        )
        grades_pub = (await session.execute(stmt)).scalars().all()
        for g in grades_pub:
            status_ant = g.status
            g.status = "Em_Analise_DIVGP"
            g.login = login
            await GradeProvider.registrar_movimentacao(
                session=session,
                grade=g,
                status_anterior=status_ant,
                status_novo="Em_Analise_DIVGP",
                acao="REABERTURA_UNIDADE_CORRECAO",
                usuario=login,
                justificativa=motivo or "Unidade reaberta pela DIVGP para correção",
                data_hora=agora
            )
        await session.commit()
        return len(grades_pub)

    @staticmethod
    async def publish_grade(session: AsyncSession, id: int, login: str, motivo_republicacao: Optional[str] = None) -> Optional[Grade]:
        """
        Publica uma grade individual e registra no histórico de movimentações quem publicou e quando.
        """
        grade = await GradeProvider.get_by_id(session, id)
        if not grade:
            return None
        agora = datetime.now()
        status_ant = grade.status
        grade.status = "Publicada"
        grade.login = login
        grade.publicado_por = login
        grade.data_publicacao = agora
        if not grade.aprovado_por:
            grade.aprovado_por = login
            grade.data_aprovacao = agora
        await session.flush()

        await GradeProvider.registrar_movimentacao(
            session=session,
            grade=grade,
            status_anterior=status_ant,
            status_novo="Publicada",
            acao="PUBLICACAO",
            usuario=login,
            justificativa=f"Escala publicada por {login}{': ' + motivo_republicacao if motivo_republicacao else ''}",
            data_hora=agora
        )
        await session.commit()
        return await GradeProvider.get_by_id(session, id)

    @staticmethod
    async def publish_all_in_unit(
        session: AsyncSession,
        unidade_id: Optional[int],
        mes: int,
        ano: int,
        login: str,
        justificativa_lote: Optional[str] = None,
        grade_ids: Optional[List[int]] = None
    ) -> Dict[str, Any]:
        """
        Publica em lote as escalas filtradas (ou de uma unidade inteira) para consulta,
        registrando em log/movimentações quem realizou a publicação e quando (sem controle de versão).
        """
        if grade_ids is None and unidade_id is not None:
            # Materializa eventuais colaboradores de férias sem grade antes da publicação em lote
            await GradeProvider.get_matrix_data(session, unidade_id, mes, ano)
        agora = datetime.now()

        if unidade_id is not None:
            stmt_uorg = select(Uorg).where(Uorg.id == unidade_id)
            uorg_obj = (await session.execute(stmt_uorg)).scalars().first()
            uorg_nome = uorg_obj.nome if uorg_obj else f"Unidade #{unidade_id}"
        else:
            uorg_nome = "Unidades Filtradas"

        condicoes = [
            Grade.mes == mes,
            Grade.ano == ano,
            Grade.status != "Publicada"
        ]
        if grade_ids is not None:
            if not grade_ids:
                return {
                    "total": 0,
                    "versao": 0,
                    "versao_id": None,
                    "is_republicacao": False,
                    "uorg_id": unidade_id,
                    "uorg_nome": uorg_nome,
                    "publicado_por": login,
                    "data_publicacao": agora.isoformat()
                }
            condicoes.append(Grade.id.in_(grade_ids))
        elif unidade_id is not None:
            condicoes.append(Grade.uorg_id == unidade_id)

        stmt = select(Grade).where(and_(*condicoes))
        res = await session.execute(stmt)
        grades_lote = res.scalars().all()
        for g in grades_lote:
            g._status_ant_temp = g.status
            g.status = "Publicada"
            g.login = login
            g.publicado_por = login
            g.data_publicacao = agora
            if not g.aprovado_por:
                g.aprovado_por = login
                g.data_aprovacao = agora
        await session.flush()

        justif_final = f"Publicação da unidade por {login}{': ' + justificativa_lote if justificativa_lote else ''}"

        for g in grades_lote:
            status_ant = getattr(g, "_status_ant_temp", "Aprovada")
            await GradeProvider.registrar_movimentacao(
                session=session,
                grade=g,
                status_anterior=status_ant,
                status_novo="Publicada",
                acao="PUBLICACAO_UNIDADE",
                usuario=login,
                justificativa=justif_final,
                data_hora=agora
            )
        await session.commit()
        return {
            "total": len(grades_lote),
            "versao": 0,
            "versao_id": None,
            "is_republicacao": False,
            "uorg_id": unidade_id,
            "uorg_nome": uorg_nome,
            "publicado_por": login,
            "data_publicacao": agora.isoformat()
        }

    @staticmethod
    async def get_opcoes_consulta_publica(session: AsyncSession) -> Dict[str, Any]:
        """
        Retorna as opções públicas de filtro (Unidades/UORGs, Postos de Serviço, Cargos,
        Escalas/Legendas e Competências com escalas publicadas) para a página de Consulta Pública.
        """
        from src.models.legenda import Legenda

        stmt_uorgs = select(Uorg).options(selectinload(Uorg.uorg_pai)).order_by(Uorg.nome)
        uorgs = (await session.execute(stmt_uorgs)).scalars().all()

        stmt_postos = select(Posto).order_by(Posto.nome)
        postos = (await session.execute(stmt_postos)).scalars().all()

        stmt_cargos = select(Cargo).order_by(Cargo.nome)
        cargos = (await session.execute(stmt_cargos)).scalars().all()

        stmt_escalas = select(Escala).order_by(Escala.sigla)
        escalas = (await session.execute(stmt_escalas)).scalars().all()

        stmt_legendas = select(Legenda).order_by(Legenda.sigla)
        legendas = (await session.execute(stmt_legendas)).scalars().all()

        # Competências (mês/ano) e unidades que já possuem escalas publicadas
        stmt_pub_info = (
            select(Grade.uorg_id, Grade.posto_id, Grade.mes, Grade.ano, func.count(Grade.id))
            .where(Grade.status == "Publicada")
            .group_by(Grade.uorg_id, Grade.posto_id, Grade.mes, Grade.ano)
        )
        res_pub = (await session.execute(stmt_pub_info)).all()

        uorgs_com_pub = set()
        postos_com_pub = set()
        posto_uorgs_pub_map: Dict[int, set] = {}
        competencias_map: Dict[tuple, int] = {}
        for u_id, p_id, m_val, a_val, qtd in res_pub:
            if u_id:
                uorgs_com_pub.add(u_id)
            if p_id:
                postos_com_pub.add(p_id)
                if u_id:
                    posto_uorgs_pub_map.setdefault(p_id, set()).add(u_id)
            chave = (int(m_val), int(a_val))
            competencias_map[chave] = competencias_map.get(chave, 0) + int(qtd)

        competencias_publicadas = [
            {"mes": k[0], "ano": k[1], "total_publicadas": v}
            for k, v in sorted(competencias_map.items(), key=lambda item: (item[0][1], item[0][0]), reverse=True)
        ]

        return {
            "unidades": [
                {
                    "id": u.id,
                    "nome": u.nome,
                    "sigla": getattr(u, "sigla", None),
                    "uorg_pai_id": u.uorg_pai_id,
                    "uorg_pai_nome": u.uorg_pai.nome if u.uorg_pai else "HC-UFPE",
                    "possui_publicadas": True
                }
                for u in uorgs
                if u.id in uorgs_com_pub
            ],
            "postos": [
                {
                    "id": p.id,
                    "nome": p.nome,
                    "uorg_id": next(iter(posto_uorgs_pub_map.get(p.id, set())), None) or p.uorg_id or p.unidade_id,
                    "uorg_ids": sorted(list(posto_uorgs_pub_map.get(p.id, set()))),
                    "possui_publicadas": True
                }
                for p in postos
                if p.id in postos_com_pub
            ],
            "cargos": [
                {"id": c.id, "nome": c.nome}
                for c in cargos
            ],
            "escalas": [
                {
                    "id": e.id,
                    "codigo": e.codigo,
                    "sigla": e.sigla,
                    "descricao": e.descricao,
                    "inicio_jornada": e.inicio_jornada.strftime("%H:%M") if e.inicio_jornada else None,
                    "fim_jornada": e.fim_jornada.strftime("%H:%M") if e.fim_jornada else None
                }
                for e in escalas
            ],
            "legendas": [
                {
                    "id": l.id,
                    "sigla": l.sigla,
                    "nome": getattr(l, "nome", None) or l.descricao,
                    "descricao": l.descricao
                }
                for l in legendas
            ],
            "competencias_publicadas": competencias_publicadas
        }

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
        """
        Consulta pública de escalas: retorna EXCLUSIVAMENTE escalas com status == 'Publicada'.
        Garante que nenhuma escala em elaboração, revisão, análise ou devolvida seja exposta.
        """
        rows = await GradeProvider.get_matrix_data(
            session=session,
            unidade_id=unidade_id,
            mes=mes,
            ano=ano,
            cargo_id=cargo_id,
            search_term=search_term,
            status_filter="Publicada",
            apenas_publicadas=True,
            posto_id=posto_id,
            incluir_subordinadas=incluir_subordinadas
        )

        # Filtro extra de segurança (Defense-in-Depth): somente registros com grade_id e grade_status == 'Publicada'
        publicadas_rows = [
            r for r in rows
            if r.get("grade_id") is not None and r.get("grade_status") == "Publicada"
        ]

        # Enriquecer com nome da unidade, último chefe de posto (elaborador) e último chefe de unidade (login e nome)
        uorgs_ids = list({r.get("uorg_id") or r.get("unidade_id") for r in publicadas_rows if (r.get("uorg_id") or r.get("unidade_id"))})
        uorgs_map: Dict[int, Dict[str, str]] = {}
        if uorgs_ids:
            stmt_u = select(Uorg).options(selectinload(Uorg.uorg_pai)).where(Uorg.id.in_(uorgs_ids))
            for u_obj in (await session.execute(stmt_u)).scalars().all():
                uorgs_map[u_obj.id] = {
                    "uorg_nome": u_obj.nome,
                    "uorg_pai_nome": u_obj.uorg_pai.nome if u_obj.uorg_pai else "HC-UFPE"
                }

        grade_ids = [int(r["grade_id"]) for r in publicadas_rows if r.get("grade_id") is not None]
        ultimo_posto_por_grade: Dict[int, str] = {}
        ultimo_unidade_por_grade: Dict[int, str] = {}
        criador_por_grade: Dict[int, str] = {}

        if grade_ids:
            stmt_movs = (
                select(GradeMovimentacao)
                .where(GradeMovimentacao.grade_id.in_(grade_ids))
                .order_by(GradeMovimentacao.data_hora.desc(), GradeMovimentacao.id.desc())
            )
            movs = (await session.execute(stmt_movs)).scalars().all()
            acoes_posto = {"ENVIO_LOTE_REVISAO", "ENVIO_REVISAO"}
            acoes_unidade = {"ENVIO_LOTE_DIVGP", "ENVIO_DIVGP", "INICIO_REVISAO"}
            for m in movs:
                gid = int(m.grade_id)
                usu = (m.usuario or "").strip()
                if not usu:
                    continue
                acao_norm = (m.acao or "").strip().upper()
                if acao_norm in acoes_posto and gid not in ultimo_posto_por_grade:
                    ultimo_posto_por_grade[gid] = usu
                if acao_norm in acoes_unidade and gid not in ultimo_unidade_por_grade:
                    ultimo_unidade_por_grade[gid] = usu
                if acao_norm == "CRIACAO_ESCALA" and gid not in criador_por_grade:
                    criador_por_grade[gid] = usu

        # Mapa de logins -> nome completo e nível (usuario_gerencias + fallback funcionarios.login_rede)
        from src.models.usuario_gerencia import UsuarioGerencia
        logins_candidatos = set()
        for r in publicadas_rows:
            gid = int(r["grade_id"])
            for cand in (
                ultimo_posto_por_grade.get(gid),
                ultimo_unidade_por_grade.get(gid),
                criador_por_grade.get(gid),
                r.get("enviado_por"),
                r.get("revisado_por"),
            ):
                if cand and str(cand).strip():
                    logins_candidatos.add(str(cand).strip().lower())

        nome_por_login: Dict[str, str] = {}
        niveis_por_login: Dict[str, set] = {}
        if logins_candidatos:
            stmt_ug = select(UsuarioGerencia.usuario, UsuarioGerencia.nome, UsuarioGerencia.nivel).where(
                func.lower(func.trim(UsuarioGerencia.usuario)).in_(list(logins_candidatos))
            )
            for usu_ug, nome_ug, nivel_ug in (await session.execute(stmt_ug)).all():
                key = (usu_ug or "").strip().lower()
                if not key:
                    continue
                if nome_ug and key not in nome_por_login:
                    nome_por_login[key] = nome_ug.strip()
                if nivel_ug:
                    niveis_por_login.setdefault(key, set()).add(nivel_ug.strip().upper())

            logins_sem_nome = [lg for lg in logins_candidatos if lg not in nome_por_login]
            if logins_sem_nome:
                stmt_func = select(Funcionario.login_rede, Funcionario.nome).where(
                    Funcionario.login_rede.isnot(None),
                    func.lower(func.trim(Funcionario.login_rede)).in_(logins_sem_nome)
                )
                for lr_f, nome_f in (await session.execute(stmt_func)).all():
                    key = (lr_f or "").strip().lower()
                    if key and nome_f and key not in nome_por_login:
                        nome_por_login[key] = nome_f.strip()

        for r in publicadas_rows:
            uid = r.get("uorg_id") or r.get("unidade_id")
            info_u = uorgs_map.get(uid, {})
            r["unidade_nome"] = info_u.get("uorg_nome", "Unidade Hospitalar")
            r["uorg_pai_nome"] = info_u.get("uorg_pai_nome", "HC-UFPE")

            gid = int(r["grade_id"])
            chefe_unid_login = ultimo_unidade_por_grade.get(gid) or (r.get("revisado_por") or "").strip() or None
            elab_posto_login = ultimo_posto_por_grade.get(gid)
            if not elab_posto_login:
                env_por = (r.get("enviado_por") or "").strip()
                if env_por and (
                    "POSTO" in niveis_por_login.get(env_por.lower(), set())
                    or not chefe_unid_login
                    or env_por.lower() != chefe_unid_login.lower()
                ):
                    elab_posto_login = env_por
                else:
                    criador = criador_por_grade.get(gid)
                    if criador and "POSTO" in niveis_por_login.get(criador.lower(), set()):
                        elab_posto_login = criador

            r["elaborador_posto_login"] = elab_posto_login
            r["elaborador_posto_nome"] = nome_por_login.get(elab_posto_login.lower()) if elab_posto_login else None
            r["chefe_unidade_login"] = chefe_unid_login
            r["chefe_unidade_nome"] = nome_por_login.get(chefe_unid_login.lower()) if chefe_unid_login else None
            # Ocultar turnos de outras unidades caso a outra grade não esteja publicada (apenas_publicadas=True já filtra em get_matrix_data)

        return {
            "mes": mes,
            "ano": ano,
            "unidade_id": unidade_id,
            "posto_id": posto_id,
            "total_publicadas": len(publicadas_rows),
            "escalas": publicadas_rows,
            "versoes_publicadas": []
        }

    @staticmethod
    async def get_consulta_publica_historico_colaborador_ou_unidade(
        session: AsyncSession,
        unidade_id: Optional[int] = None,
        posto_id: Optional[int] = None,
        search_term: Optional[str] = None,
        ano: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Lista o histórico de escalas publicadas (incluindo meses/anos anteriores) e versões publicadas,
        filtrando exclusivamente escalas com status == 'Publicada'.
        """
        stmt = (
            select(Grade, Funcionario, Uorg, Posto, Cargo)
            .join(Funcionario, Funcionario.id == Grade.funcionario_id)
            .outerjoin(Uorg, Uorg.id == Grade.uorg_id)
            .outerjoin(Posto, Posto.id == Grade.posto_id)
            .outerjoin(Cargo, Cargo.id == Funcionario.cargo_id)
            .where(Grade.status == "Publicada")
        )
        if unidade_id:
            stmt = stmt.where(Grade.uorg_id == unidade_id)
        if posto_id:
            stmt = stmt.where(Grade.posto_id == posto_id)
        if ano:
            stmt = stmt.where(Grade.ano == ano)
        if search_term and search_term.strip():
            term = f"%{search_term.strip()}%"
            stmt = stmt.where(
                or_(
                    Funcionario.nome.ilike(term),
                    Funcionario.matricula.ilike(term)
                )
            )
        stmt = stmt.order_by(Grade.ano.desc(), Grade.mes.desc(), Funcionario.nome.asc()).limit(200)
        res = await session.execute(stmt)
        historico = []
        for g, f, u, p, c in res.all():
            historico.append({
                "grade_id": g.id,
                "funcionario_id": f.id,
                "matricula": f.matricula,
                "nome": f.nome,
                "cargo": c.nome if c else "-",
                "unidade_id": u.id if u else g.uorg_id,
                "unidade_nome": u.nome if u else f"Unidade #{g.uorg_id}",
                "posto_id": p.id if p else None,
                "posto_nome": p.nome if p else "Geral",
                "mes": g.mes,
                "ano": g.ano,
                "status": "Publicada",
                "versao_publicada": g.versao_publicada or 1,
                "publicado_por": g.publicado_por or g.login,
                "data_publicacao": (g.data_publicacao or g.data_alteracao).isoformat() if (g.data_publicacao or g.data_alteracao) else None
            })
        return historico

    @staticmethod
    async def get_historico_escalas_publicadas_unidades(
        session: AsyncSession,
        unidade_id: Optional[int] = None,
        mes: Optional[int] = None,
        ano: Optional[int] = None,
        search_unidade: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Retorna o histórico estruturado de escalas publicadas por Unidade e Competência (Mês/Ano),
        permitindo consulta dos meses anteriores no formato:
        Unidade | Competência (ex: Dezembro/2026) | Versão (1, 2...) | Publicação (Publicada / Republicada).
        Combina os registros versionados de UnidadePublicacaoVersao com eventuais grades publicadas legadas.
        """
        meses_nomes = [
            "Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho",
            "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro"
        ]

        itens_historico: List[Dict[str, Any]] = []

        stmt_g = (
            select(
                Grade.uorg_id,
                Uorg.nome,
                Grade.mes,
                Grade.ano,
                func.count(Grade.id),
                func.max(Grade.publicado_por),
                func.max(Grade.login),
                func.max(Grade.data_publicacao),
                func.max(Grade.data_alteracao)
            )
            .outerjoin(Uorg, Uorg.id == Grade.uorg_id)
            .where(Grade.status == "Publicada")
            .group_by(Grade.uorg_id, Uorg.nome, Grade.mes, Grade.ano)
        )
        if unidade_id:
            stmt_g = stmt_g.where(Grade.uorg_id == unidade_id)
        if mes:
            stmt_g = stmt_g.where(Grade.mes == mes)
        if ano:
            stmt_g = stmt_g.where(Grade.ano == ano)

        for row in (await session.execute(stmt_g)).all():
            u_id, u_nome, m_val, a_val, qtd_grades, pub_por, login_fallback, dt_pub, dt_alt = row
            nome_resolvido = u_nome or f"Unidade #{u_id}"
            if search_unidade and search_unidade.strip():
                if search_unidade.strip().lower() not in nome_resolvido.lower():
                    continue
            m_nome = meses_nomes[m_val - 1] if 1 <= m_val <= 12 else str(m_val)
            dt_final = dt_pub or dt_alt
            itens_historico.append({
                "id": f"grp-{u_id}-{m_val}-{a_val}",
                "versao_id": None,
                "unidade_id": u_id,
                "unidade": nome_resolvido,
                "uorg_pai_nome": "HC-UFPE",
                "mes": m_val,
                "ano": a_val,
                "competencia": f"{m_nome}/{a_val}",
                "versao": 0,
                "publicacao": "Publicada",
                "is_republicacao": False,
                "total_escalas_publicadas": int(qtd_grades or 0),
                "total_colaboradores_unidade": int(qtd_grades or 0),
                "publicado_por": pub_por or login_fallback or "DIVGP",
                "data_publicacao": dt_final.isoformat() if hasattr(dt_final, "isoformat") else (str(dt_final) if dt_final else None),
                "motivo_republicacao": None,
                "possui_snapshot": False
            })

        itens_historico.sort(
            key=lambda x: (-int(x["ano"]), -int(x["mes"]), (x["unidade"] or "").lower())
        )
        return itens_historico

    @staticmethod
    async def get_indicators(
        session: AsyncSession,
        unidade_id: Optional[int],
        mes: int,
        ano: int,
        posto_id: Optional[int] = None,
        cargo_id: Optional[int] = None,
        search_term: Optional[str] = None,
        incluir_subordinadas: bool = True
    ) -> Dict[str, int]:
        """
        Calcula os 3 indicadores de gestão da unidade para o mês de referência:
        1. Total de colaboradores no setor/unidade (respeitando filtros de posto, cargo e busca)
        2. Colaboradores de férias no mês
        3. Colaboradores com múltiplas lotações
        """
        _, last_day = calendar.monthrange(ano, mes)
        start_of_month = date(ano, mes, 1)
        end_of_month = date(ano, mes, last_day)

        target_uorg_ids = []
        if unidade_id:
            if incluir_subordinadas:
                from src.providers.uorg_provider import UorgProvider
                target_uorg_ids = await UorgProvider.get_descendant_ids(session, unidade_id)
            else:
                target_uorg_ids = [unidade_id]

        # 1. Obter colaboradores ativos na unidade
        lotacao_filters = [
            FuncionarioLotacao.data_inicio <= end_of_month,
            or_(
                FuncionarioLotacao.data_fim.is_(None),
                FuncionarioLotacao.data_fim >= start_of_month
            )
        ]
        if target_uorg_ids:
            lotacao_filters.append(FuncionarioLotacao.uorg_id.in_(target_uorg_ids))
        if posto_id:
            lotacao_filters.append(FuncionarioLotacao.posto_id == posto_id)

        stmt_lotacoes = (
            select(FuncionarioLotacao.funcionario_id)
            .where(and_(*lotacao_filters))
            .distinct()
        )
        result_lotacoes = await session.execute(stmt_lotacoes)
        lot_ids = set(result_lotacoes.scalars().all())

        grade_filters = [
            Grade.mes == mes,
            Grade.ano == ano
        ]
        if target_uorg_ids:
            grade_filters.append(Grade.uorg_id.in_(target_uorg_ids))
        if posto_id:
            grade_filters.append(Grade.posto_id == posto_id)

        if target_uorg_ids or posto_id:
            stmt_grades_func = (
                select(Grade.funcionario_id)
                .where(and_(*grade_filters))
                .distinct()
            )
            result_grades_func = await session.execute(stmt_grades_func)
            grade_func_ids = set(result_grades_func.scalars().all())
            func_ids = list(lot_ids.union(grade_func_ids))
        else:
            func_ids = list(lot_ids)

        if not func_ids:
            return {
                "total_colaboradores": 0,
                "total_ferias": 0,
                "total_multiplas_lotacoes": 0
            }

        # Aplicar filtros de cargo e busca textual se fornecidos
        if cargo_id or search_term:
            func_conds = [Funcionario.id.in_(func_ids)]
            if cargo_id:
                func_conds.append(Funcionario.cargo_id == cargo_id)
            if search_term:
                term = f"%{search_term.strip()}%"
                func_conds.append(
                    or_(
                        Funcionario.nome.ilike(term),
                        Funcionario.matricula.ilike(term)
                    )
                )
            stmt_filter_funcs = select(Funcionario.id).where(and_(*func_conds))
            res_filter = await session.execute(stmt_filter_funcs)
            func_ids = list(res_filter.scalars().all())

        if not func_ids:
            return {
                "total_colaboradores": 0,
                "total_ferias": 0,
                "total_multiplas_lotacoes": 0
            }

        total_colaboradores = len(func_ids)

        # 2. Total de colaboradores de férias no mês
        stmt_ferias = (
            select(FuncionarioFerias.funcionario_id)
            .where(
                and_(
                    FuncionarioFerias.funcionario_id.in_(func_ids),
                    FuncionarioFerias.data_inicio <= end_of_month,
                    FuncionarioFerias.data_fim >= start_of_month
                )
            )
            .distinct()
        )
        result_ferias = await session.execute(stmt_ferias)
        total_ferias = len(result_ferias.scalars().all())

        # 3. Total de colaboradores com múltiplas lotações ativas
        stmt_multiplas = (
            select(FuncionarioLotacao.funcionario_id)
            .where(
                and_(
                    FuncionarioLotacao.funcionario_id.in_(func_ids),
                    FuncionarioLotacao.data_inicio <= end_of_month,
                    or_(
                        FuncionarioLotacao.data_fim.is_(None),
                        FuncionarioLotacao.data_fim >= start_of_month
                    )
                )
            )
            .group_by(FuncionarioLotacao.funcionario_id)
            .having(func.count(FuncionarioLotacao.id) > 1)
        )
        result_multiplas = await session.execute(stmt_multiplas)
        total_multiplas = len(result_multiplas.scalars().all())

        return {
            "total_colaboradores": total_colaboradores,
            "total_ferias": total_ferias,
            "total_multiplas_lotacoes": total_multiplas,
            "total_inconsistencias": 0
        }

    @staticmethod
    async def create(
        session: AsyncSession,
        grade_data: dict,
        dias_data: List[dict],
        login: str
    ) -> Grade:
        grade_data["login"] = login
        if "unidade_id" in grade_data and "uorg_id" not in grade_data:
            grade_data["uorg_id"] = grade_data.pop("unidade_id")
        status_novo = grade_data.get("status", "Rascunho")
        agora = datetime.now()
        if status_novo in ("Enviada_Superior", "Enviada", "Aguardando_Revisao"):
            grade_data["enviado_por"] = login
            grade_data["data_envio"] = agora
        elif status_novo in ("Em_Revisao", "Aguardando_DIVGP"):
            grade_data["revisado_por"] = login
            grade_data["data_revisao"] = agora
        elif status_novo == "Aprovada":
            grade_data["aprovado_por"] = login
            grade_data["data_aprovacao"] = agora
        elif status_novo == "Publicada":
            grade_data["publicado_por"] = login
            grade_data["data_publicacao"] = agora
        nova_grade = Grade(**grade_data)
        for d in dias_data:
            nova_grade.dias.append(GradeDia(
                dia=d["dia"],
                escala_id=d.get("escala_id"),
                legenda_sigla=d.get("legenda_sigla"),
                descricao=d.get("descricao")
            ))
        session.add(nova_grade)
        await session.flush()
        await GradeProvider.registrar_movimentacao(
            session=session,
            grade=nova_grade,
            status_anterior=None,
            status_novo=status_novo,
            acao="CRIACAO_ESCALA",
            usuario=login,
            justificativa=nova_grade.observacao or "Escala criada",
            data_hora=agora
        )
        await session.commit()
        return await GradeProvider.get_by_id(session, nova_grade.id)

    @staticmethod
    async def update(
        session: AsyncSession,
        id: int,
        grade_data: dict,
        dias_data: Optional[List[dict]],
        login: str
    ) -> Optional[Grade]:
        grade = await GradeProvider.get_by_id(session, id)
        if not grade:
            return None

        status_ant = grade.status
        agora = datetime.now()
        grade.login = login
        if "unidade_id" in grade_data and "uorg_id" not in grade_data:
            grade_data["uorg_id"] = grade_data.pop("unidade_id")
        for key, value in grade_data.items():
            if hasattr(grade, key):
                setattr(grade, key, value)

        status_novo = grade.status
        if status_novo != status_ant:
            if status_novo in ("Enviada_Superior", "Enviada", "Aguardando_Revisao"):
                grade.enviado_por = login
                grade.data_envio = agora
            elif status_novo in ("Em_Revisao", "Aguardando_DIVGP"):
                grade.revisado_por = login
                grade.data_revisao = agora
            elif status_novo == "Aprovada":
                grade.aprovado_por = login
                grade.data_aprovacao = agora
            elif status_novo == "Publicada":
                grade.publicado_por = login
                grade.data_publicacao = agora
            elif status_novo in ("Devolvida", "Devolvida_Correcao"):
                grade.devolvido_por = login
                grade.data_devolucao = agora
                if grade.observacao:
                    grade.justificativa_devolucao = grade.observacao

            await GradeProvider.registrar_movimentacao(
                session=session,
                grade=grade,
                status_anterior=status_ant,
                status_novo=status_novo,
                acao="ALTERACAO_STATUS",
                usuario=login,
                justificativa=grade.observacao or f"Status alterado de {status_ant} para {status_novo}",
                data_hora=agora
            )

        if dias_data is not None:
            await session.execute(delete(GradeDia).where(GradeDia.grade_id == id))
            await session.flush()
            session.expire(grade, ["dias"])

            for d in dias_data:
                d_item = GradeDia(
                    grade_id=id,
                    dia=d["dia"],
                    escala_id=d.get("escala_id"),
                    legenda_sigla=d.get("legenda_sigla"),
                    descricao=d.get("descricao")
                )
                session.add(d_item)
            await session.flush()
            session.expire(grade, ["dias"])

        await session.commit()
        return await GradeProvider.get_by_id(session, id)

    @staticmethod
    async def delete(session: AsyncSession, id: int) -> bool:
        await session.execute(delete(GradeDia).where(GradeDia.grade_id == id))
        stmt = delete(Grade).where(Grade.id == id)
        result = await session.execute(stmt)
        await session.commit()
        return result.rowcount > 0

    @staticmethod
    async def copy_grade(
        session: AsyncSession,
        source_func_id: Optional[int],
        source_unidade_id: int,
        source_mes: int,
        source_ano: int,
        target_func_ids: List[int],
        target_unidade_id: int,
        target_mes: int,
        target_ano: int,
        login: str,
        source_func_ids: Optional[List[int]] = None,
        target_posto_id: Optional[int] = None
    ) -> List[Grade]:
        """
        Copia a grade de um colaborador de origem (ou múltiplos colaboradores de origem para si mesmos)
        mantendo o mesmo colaborador e mesmo posto de serviço.
        """
        _, target_last_day = calendar.monthrange(target_ano, target_mes)
        start_of_target_month = date(target_ano, target_mes, 1)
        end_of_target_month = date(target_ano, target_mes, target_last_day)

        # 1. Buscar feriados do mês de destino
        stmt_feriados = select(Feriado).where(
            and_(
                Feriado.data >= start_of_target_month,
                Feriado.data <= end_of_target_month
            )
        )
        res_feriados = await session.execute(stmt_feriados)
        feriados_alvo_dias = {f.data.day for f in res_feriados.scalars().all()}

        # 2. Buscar férias cadastradas no mês de destino para os funcionários envolvidos
        todos_target_ids = list(set((source_func_ids or []) + target_func_ids))
        stmt_ferias = select(FuncionarioFerias).where(
            and_(
                FuncionarioFerias.funcionario_id.in_(todos_target_ids),
                FuncionarioFerias.data_inicio <= end_of_target_month,
                FuncionarioFerias.data_fim >= start_of_target_month
            )
        )
        res_ferias = await session.execute(stmt_ferias)
        ferias_por_func = {}
        for ff in res_ferias.scalars().all():
            if ff.funcionario_id not in ferias_por_func:
                ferias_por_func[ff.funcionario_id] = []
            ferias_por_func[ff.funcionario_id].append(ff)

        def is_afastamento_ou_ferias_ou_feriado(sigla: Optional[str], descricao: Optional[str]) -> bool:
            """Verifica se a sigla ou descrição representa férias, feriado ou afastamento"""
            if not sigla:
                return False
            s = sigla.strip().upper()
            d = (descricao or "").strip().upper()

            # Se for um turno válido de trabalho (diarista ou plantonista), NÃO bloqueia a cópia mesmo se a descrição citar feriado
            if (
                (s in GradeProvider.TURNOS_DIARISTA_MAP or s in GradeProvider.TURNOS_PLANTONISTA_MAP)
                and s not in ["FD", "FD6", "FD8", "FR", "FER", "FERIADO"]
                and not s.startswith("FE")
            ):
                return False

            # Férias
            if s in ["FE", "FERIAS"] or s.startswith("FE") or "FÉRIAS" in d or "FERIAS" in d:
                return True
            # Feriados
            if s in ["FR", "FD0", "FERIADO"] or "FERIADO" in d:
                return True
            # Afastamentos / Licenças / Recesso
            if s in ["LM", "LP", "A", "FJ", "LIC", "LMS", "LMT", "AF", "AFASTAMENTO", "RC", "RECESSO"] or "LICENÇA" in d or "LICENCA" in d or "AFASTAMENTO" in d or "RECESSO" in d:
                return True
            # Abonos
            if s.startswith("AB"):
                return True
            return False

        _, source_last_day = calendar.monthrange(source_ano, source_mes)
        source_first_wd = date(source_ano, source_mes, 1).weekday()  # 0=Seg .. 6=Dom
        target_first_wd = start_of_target_month.weekday()
        # Primeiro dia do mês de origem que cai no mesmo dia da semana do dia 01 do mês de destino
        start_src_day = 1 + ((target_first_wd - source_first_wd) % 7)

        def map_target_day_to_source_day(target_day_num: int) -> int:
            """
            Mapeia cada dia do mês destino para o dia correspondente do mês origem
            alinhado pelo dia da semana (Seg->Seg, Ter->Ter, ..., Dom->Dom).
            Quando o deslocamento ultrapassa o último dia do mês origem, recua exatamente
            28 dias (4 semanas completas), preservando dia da semana e ciclos 12x36.
            """
            if source_ano == target_ano and source_mes == target_mes:
                return target_day_num
            raw_src_day = start_src_day + (target_day_num - 1)
            if raw_src_day > source_last_day:
                raw_src_day -= 28
            return raw_src_day

        def build_dias_copiados(src_grade_obj: Grade, func_ferias_list: list) -> List[Dict[str, Any]]:
            source_dias = {d.dia: d for d in src_grade_obj.dias}

            # Fallback por dia da semana caso o dia mapeado na origem tenha sido feriado/férias/recesso
            turnos_validos_por_wd: Dict[int, List[GradeDia]] = {}
            for d_num in range(1, source_last_day + 1):
                d_obj = source_dias.get(d_num)
                if d_obj and d_obj.legenda_sigla and not is_afastamento_ou_ferias_ou_feriado(d_obj.legenda_sigla, d_obj.descricao):
                    wd_src = date(source_ano, source_mes, d_num).weekday()
                    turnos_validos_por_wd.setdefault(wd_src, []).append(d_obj)

            dias_para_inserir: List[Dict[str, Any]] = []
            for dia_num in range(1, target_last_day + 1):
                dia_date = date(target_ano, target_mes, dia_num)

                # Se o colaborador estiver de férias nesse dia no mês destino, bloqueia cópia de escala de trabalho e insere 'FE' (exceto domingos)
                if any(ff.data_inicio <= dia_date <= ff.data_fim for ff in func_ferias_list):
                    if dia_date.weekday() != 6:
                        dias_para_inserir.append({
                            "dia": dia_num,
                            "escala_id": None,
                            "legenda_sigla": "FE",
                            "descricao": "Férias"
                        })
                    continue

                # Se o dia no mês destino for feriado, NÃO copia escala de trabalho para ele
                if dia_num in feriados_alvo_dias:
                    continue

                mapped_src_day = map_target_day_to_source_day(dia_num)
                src_dia = source_dias.get(mapped_src_day)
                if not src_dia:
                    continue

                # Se na origem o dia mapeado era férias, feriado, recesso ou afastamento,
                # tenta recuperar o turno habitual desse mesmo dia da semana em outra semana do mês de origem
                if is_afastamento_ou_ferias_ou_feriado(src_dia.legenda_sigla, src_dia.descricao):
                    if source_ano == target_ano and source_mes == target_mes:
                        continue
                    candidatos_wd = turnos_validos_por_wd.get(dia_date.weekday(), [])
                    if not candidatos_wd:
                        continue
                    # Escolhe o turno mais frequente nesse dia da semana no mês de origem
                    freq_sigla: Dict[str, int] = {}
                    for cand in candidatos_wd:
                        key_s = (cand.legenda_sigla or "").strip().upper()
                        freq_sigla[key_s] = freq_sigla.get(key_s, 0) + 1
                    melhor_sigla = max(freq_sigla.items(), key=lambda kv: kv[1])[0]
                    src_dia = next(
                        (c for c in candidatos_wd if (c.legenda_sigla or "").strip().upper() == melhor_sigla),
                        candidatos_wd[0]
                    )

                dias_para_inserir.append({
                    "dia": dia_num,
                    "escala_id": src_dia.escala_id,
                    "legenda_sigla": src_dia.legenda_sigla,
                    "descricao": src_dia.descricao
                })

            return dias_para_inserir

        created_or_updated_grades = []

        # Cenário 1: Cópia de múltiplos colaboradores de origem para si mesmos no mês/ano destino
        # Se source_func_ids for fornecido, a cópia é 1-para-1 (cada funcionário da origem para o mesmo funcionário no destino)
        if source_func_ids and len(source_func_ids) > 0:
            funcs_to_copy = [fid for fid in source_func_ids if fid in target_func_ids]
            if not funcs_to_copy:
                funcs_to_copy = target_func_ids

            for f_id in funcs_to_copy:
                src_grade = await GradeProvider.get_by_funcionario_unidade_mes_ano(
                    session, f_id, source_unidade_id, source_mes, source_ano
                )
                if not src_grade:
                    continue

                posto_final = target_posto_id or src_grade.posto_id

                existing_grade = await GradeProvider.get_by_funcionario_unidade_mes_ano(
                    session, f_id, target_unidade_id, target_mes, target_ano, posto_id=posto_final
                )

                func_ferias_list = ferias_por_func.get(f_id, [])
                dias_para_inserir = build_dias_copiados(src_grade, func_ferias_list)

                if existing_grade:
                    updated = await GradeProvider.update(
                        session,
                        existing_grade.id,
                        {
                            "status": "Rascunho",
                            "posto_id": posto_final,
                            "observacao": f"Escala copiada de {source_mes}/{source_ano}"
                        },
                        dias_para_inserir,
                        login
                    )
                    created_or_updated_grades.append(updated)
                else:
                    created = await GradeProvider.create(
                        session,
                        {
                            "funcionario_id": f_id,
                            "unidade_id": target_unidade_id,
                            "posto_id": posto_final,
                            "mes": target_mes,
                            "ano": target_ano,
                            "status": "Rascunho",
                            "observacao": f"Escala copiada de {source_mes}/{source_ano}"
                        },
                        dias_para_inserir,
                        login
                    )
                    created_or_updated_grades.append(created)

            await session.commit()
            return created_or_updated_grades

        # Cenário 2: Cópia padrão de um colaborador de origem (source_func_id) para target_func_ids
        if not source_func_id:
            raise ValueError("Colaborador de origem não especificado.")

        source_grade = await GradeProvider.get_by_funcionario_unidade_mes_ano(
            session, source_func_id, source_unidade_id, source_mes, source_ano
        )
        if not source_grade:
            raise ValueError("Grade de origem não encontrada.")

        for target_func_id in target_func_ids:
            posto_final = target_posto_id or source_grade.posto_id
            existing_grade = await GradeProvider.get_by_funcionario_unidade_mes_ano(
                session, target_func_id, target_unidade_id, target_mes, target_ano, posto_id=posto_final
            )

            func_ferias_list = ferias_por_func.get(target_func_id, [])
            dias_para_inserir = build_dias_copiados(source_grade, func_ferias_list)

            posto_final = target_posto_id or source_grade.posto_id

            if existing_grade:
                updated = await GradeProvider.update(
                    session,
                    existing_grade.id,
                    {
                        "status": "Rascunho",
                        "posto_id": posto_final,
                        "observacao": f"Copiada de {source_grade.funcionario_id} ({source_mes}/{source_ano})"
                    },
                    dias_para_inserir,
                    login
                )
                created_or_updated_grades.append(updated)
            else:
                created = await GradeProvider.create(
                    session,
                    {
                        "funcionario_id": target_func_id,
                        "unidade_id": target_unidade_id,
                        "posto_id": posto_final,
                        "mes": target_mes,
                        "ano": target_ano,
                        "status": "Rascunho",
                        "observacao": f"Copiada de {source_grade.funcionario_id} ({source_mes}/{source_ano})"
                    },
                    dias_para_inserir,
                    login
                )
                created_or_updated_grades.append(created)

        await session.commit()
        return created_or_updated_grades
