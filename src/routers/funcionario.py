from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional
from datetime import datetime, date
from pydantic import BaseModel, ConfigDict
from src.resources.database import get_app_db_session
from src.controllers.funcionario_controller import FuncionarioController
from src.providers.funcionario_provider import FuncionarioProvider
from src.providers.posto_provider import PostoProvider
from src.auth.auth import auth_handler
from src.routers.gerencia import get_current_user_info, require_divgp_or_admin, require_uorg_or_admin

router = APIRouter(
    prefix="/api/funcionarios",
    tags=["Funcionarios"],
    dependencies=[Depends(auth_handler.decode_token)]
)

# --- Schemas ---
class CargoNested(BaseModel):
    id: int
    nome: Optional[str] = ""
    model_config = ConfigDict(from_attributes=True)

class EscalaNested(BaseModel):
    id: int
    codigo: Optional[str] = ""
    sigla: Optional[str] = ""
    descricao: Optional[str] = ""
    model_config = ConfigDict(from_attributes=True)

class VinculoNested(BaseModel):
    id: int
    nome: Optional[str] = ""
    model_config = ConfigDict(from_attributes=True)

class UorgNested(BaseModel):
    id: int
    codigo: Optional[str] = None
    sigla: Optional[str] = None
    nome: Optional[str] = ""
    model_config = ConfigDict(from_attributes=True)

class UnidadeNested(BaseModel):
    id: int
    nome: Optional[str] = ""
    model_config = ConfigDict(from_attributes=True)

class PostoNested(BaseModel):
    id: int
    nome: Optional[str] = ""
    model_config = ConfigDict(from_attributes=True)

# Lotacao
class FuncionarioLotacaoBase(BaseModel):
    uorg_id: Optional[int] = None
    unidade_id: Optional[int] = None
    posto_id: Optional[int] = None
    data_inicio: date
    data_fim: Optional[date] = None

class FuncionarioLotacaoCreate(FuncionarioLotacaoBase):
    pass

class FuncionarioLotacaoUpdate(BaseModel):
    uorg_id: Optional[int] = None
    unidade_id: Optional[int] = None
    posto_id: Optional[int] = None
    data_inicio: Optional[date] = None
    data_fim: Optional[date] = None

class FuncionarioLotacaoResponse(FuncionarioLotacaoBase):
    id: int
    uorg: Optional[UorgNested] = None
    unidade: Optional[UnidadeNested] = None
    posto: Optional[PostoNested] = None
    model_config = ConfigDict(from_attributes=True)

# Ferias
class FuncionarioFeriasBase(BaseModel):
    data_inicio: date
    data_fim: date
    origem_dados: Optional[str] = "CADASTRO_DIVGP"
    lote_importacao: Optional[str] = None
    observacao: Optional[str] = None

class FuncionarioFeriasCreate(FuncionarioFeriasBase):
    pass

class FuncionarioFeriasUpdate(BaseModel):
    data_inicio: date
    data_fim: date
    origem_dados: Optional[str] = None
    lote_importacao: Optional[str] = None
    observacao: Optional[str] = None

class FuncionarioFeriasResponse(FuncionarioFeriasBase):
    id: int
    login: Optional[str] = ""
    data_alteracao: Optional[datetime] = None
    model_config = ConfigDict(from_attributes=True)

class FeriasImportItemRequest(BaseModel):
    matricula: str
    data_inicio: str
    data_fim: str
    observacao: Optional[str] = None

class FeriasImportLoteRequest(BaseModel):
    registros: List[FeriasImportItemRequest]
    origem_dados: Optional[str] = "IMPORTACAO_PLANILHA"
    lote_importacao: Optional[str] = None
    apenas_validar: bool = False

# Funcionario
class FuncionarioBase(BaseModel):
    matricula: str
    nome: str
    login_rede: Optional[str] = None
    carga_horaria: int = 40
    cargo_id: int
    escala_id: int
    vinculo_id: Optional[int] = None

class FuncionarioCreate(FuncionarioBase):
    pass

class FuncionarioUpdate(BaseModel):
    matricula: Optional[str] = None
    nome: Optional[str] = None
    login_rede: Optional[str] = None
    carga_horaria: Optional[int] = None
    cargo_id: Optional[int] = None
    escala_id: Optional[int] = None
    vinculo_id: Optional[int] = None

class FuncionarioResponse(FuncionarioBase):
    id: int
    cargo: Optional[CargoNested] = None
    escala: Optional[EscalaNested] = None
    vinculo: Optional[VinculoNested] = None
    lotacoes: List[FuncionarioLotacaoResponse] = []
    ferias: List[FuncionarioFeriasResponse] = []
    login: Optional[str] = ""
    data_alteracao: Optional[datetime] = None
    model_config = ConfigDict(from_attributes=True)

# --- Routes ---
@router.get("/ferias/consolidado")
async def get_ferias_consolidado(
    mes: Optional[int] = None,
    ano: Optional[int] = None,
    uorg_id: Optional[int] = None,
    search: Optional[str] = None,
    origem_dados: Optional[str] = None,
    session: AsyncSession = Depends(get_app_db_session)
):
    """
    Retorna a Fonte Única de Dados de Férias consolidada para consulta, auditoria de origem oficial
    e verificação de sincronização com as escalas.
    """
    return await FuncionarioController.get_ferias_consolidado(
        session=session,
        mes=mes,
        ano=ano,
        uorg_id=uorg_id,
        search=search,
        origem_dados=origem_dados
    )

@router.post("/ferias/importar-lote")
async def importar_ferias_lote(
    data: FeriasImportLoteRequest,
    session: AsyncSession = Depends(get_app_db_session),
    user_info: dict = Depends(get_current_user_info)
):
    """
    Processo controlado de importação de férias em lote (CSV/TSV/Planilha RH) exclusivo para a DIVGP,
    com pré-validação e sincronização automática das escalas.
    """
    return await FuncionarioController.importar_ferias_controlado(
        session=session,
        registros=[r.model_dump() for r in data.registros],
        login=user_info["username"],
        user_groups=user_info["groups"],
        origem_dados=data.origem_dados or "IMPORTACAO_PLANILHA",
        lote_importacao=data.lote_importacao,
        apenas_validar=data.apenas_validar
    )

@router.post("/ferias/ressincronizar-escalas")
async def ressincronizar_ferias_escalas(
    mes: Optional[int] = None,
    ano: Optional[int] = None,
    uorg_id: Optional[int] = None,
    session: AsyncSession = Depends(get_app_db_session),
    user_info: dict = Depends(get_current_user_info)
):
    """
    Força a atualização e sincronização automática de todos os períodos da Fonte Única de Férias
    com as grades de elaboração de escala.
    """
    return await FuncionarioController.ressincronizar_todas_ferias_grades(
        session=session,
        login=user_info["username"],
        user_groups=user_info["groups"],
        mes=mes,
        ano=ano,
        uorg_id=uorg_id
    )

@router.get("", response_model=List[FuncionarioResponse])
async def get_all(session: AsyncSession = Depends(get_app_db_session)):
    return await FuncionarioController.get_all(session)

@router.get("/{id}", response_model=FuncionarioResponse)
async def get_by_id(id: int, session: AsyncSession = Depends(get_app_db_session)):
    return await FuncionarioController.get_by_id(session, id)

async def _validar_colaborador_na_unidade_usuario(
    session: AsyncSession,
    funcionario_id: int,
    user_info: dict
):
    """
    Garante que o Chefe de Unidade (não-admin) só gerencie alocações em postos de serviço
    para profissionais com lotação ativa na sua própria unidade organizacional.
    """
    if user_info.get("is_admin"):
        return None
    funcionario = await FuncionarioProvider.get_by_id(session, funcionario_id)
    if not funcionario:
        raise HTTPException(status_code=404, detail="Colaborador não encontrado.")
    allowed_uorgs = {int(u) for u in (user_info.get("uorg_ids") or [])}
    tem_lotacao_na_unidade = any(
        lot.data_fim is None and (
            (lot.uorg_id is not None and int(lot.uorg_id) in allowed_uorgs) or
            (getattr(lot, "unidade_id", None) is not None and int(lot.unidade_id) in allowed_uorgs)
        )
        for lot in (funcionario.lotacoes or [])
    )
    if not tem_lotacao_na_unidade:
        raise HTTPException(
            status_code=403,
            detail="Acesso negado: o Chefe de Unidade só pode alocar profissionais lotados na sua própria unidade organizacional."
        )
    return funcionario


@router.post("", response_model=FuncionarioResponse)
async def create(
    data: FuncionarioCreate, 
    session: AsyncSession = Depends(get_app_db_session),
    user_info: dict = Depends(require_divgp_or_admin)
):
    return await FuncionarioController.create(session, data.model_dump(), user_info["username"])

@router.put("/{id}", response_model=FuncionarioResponse)
async def update(
    id: int, 
    data: FuncionarioUpdate, 
    session: AsyncSession = Depends(get_app_db_session),
    user_info: dict = Depends(require_divgp_or_admin)
):
    return await FuncionarioController.update(session, id, data.model_dump(exclude_unset=True), user_info["username"])

@router.delete("/{id}")
async def delete(
    id: int, 
    session: AsyncSession = Depends(get_app_db_session),
    user_info: dict = Depends(require_divgp_or_admin)
):
    return await FuncionarioController.delete(session, id)

@router.post("/lotacoes/ajustar-inicio-abertas")
async def ajustar_inicio_lotacoes_abertas(
    session: AsyncSession = Depends(get_app_db_session),
    user_info: dict = Depends(require_divgp_or_admin)
):
    return await FuncionarioController.ajustar_inicio_lotacoes_abertas(session, user_info["username"])

# --- Routes for Lotacao ---
@router.post("/{id}/lotacoes", response_model=FuncionarioLotacaoResponse)
async def add_lotacao(
    id: int,
    data: FuncionarioLotacaoCreate,
    session: AsyncSession = Depends(get_app_db_session),
    user_info: dict = Depends(require_uorg_or_admin)
):
    await _validar_colaborador_na_unidade_usuario(session, id, user_info)
    payload = data.model_dump()
    if not user_info.get("is_admin"):
        posto_id = payload.get("posto_id")
        if not posto_id:
            raise HTTPException(
                status_code=400,
                detail="O Chefe de Unidade deve selecionar um Posto de Serviço para alocar o profissional."
            )
        posto = await PostoProvider.get_by_id(session, int(posto_id))
        if not posto:
            raise HTTPException(status_code=404, detail="Posto de Serviço selecionado não encontrado.")
        # O posto de serviço pode pertencer à própria unidade ou a outra unidade; garante UORG consistente
        if posto.uorg_id and not (payload.get("uorg_id") or payload.get("unidade_id")):
            payload["uorg_id"] = posto.uorg_id
    return await FuncionarioController.add_lotacao(session, id, payload, user_info["username"])

@router.put("/{id}/lotacoes/{lotacao_id}", response_model=FuncionarioLotacaoResponse)
async def update_lotacao(
    id: int,
    lotacao_id: int,
    data: FuncionarioLotacaoUpdate,
    session: AsyncSession = Depends(get_app_db_session),
    user_info: dict = Depends(require_uorg_or_admin)
):
    funcionario = await _validar_colaborador_na_unidade_usuario(session, id, user_info)
    payload = data.model_dump(exclude_unset=True)
    if not user_info.get("is_admin"):
        allowed_uorgs = {int(u) for u in (user_info.get("uorg_ids") or [])}
        lotacoes = funcionario.lotacoes or []
        target_lot = next((l for l in lotacoes if l.id == lotacao_id), None)
        if not target_lot:
            raise HTTPException(status_code=404, detail="Lotação não encontrada para este colaborador.")
        new_uorg = payload.get("uorg_id") if "uorg_id" in payload else payload.get("unidade_id")
        leaving_unit = (
            payload.get("data_fim") is not None
            or (new_uorg is not None and int(new_uorg) not in allowed_uorgs)
        )
        if leaving_unit:
            outras_ativas_na_unidade = [
                l for l in lotacoes
                if l.id != lotacao_id and l.data_fim is None and (
                    (l.uorg_id is not None and int(l.uorg_id) in allowed_uorgs) or
                    (getattr(l, "unidade_id", None) is not None and int(l.unidade_id) in allowed_uorgs)
                )
            ]
            if not outras_ativas_na_unidade:
                raise HTTPException(
                    status_code=400,
                    detail="Não é possível encerrar ou transferir a única lotação ativa do colaborador na sua unidade. Apenas a DIVGP pode desvincular o profissional da unidade de origem."
                )
    return await FuncionarioController.update_lotacao(session, id, lotacao_id, payload, user_info["username"])

@router.delete("/{id}/lotacoes/{lotacao_id}")
async def remove_lotacao(
    id: int,
    lotacao_id: int,
    session: AsyncSession = Depends(get_app_db_session),
    user_info: dict = Depends(require_uorg_or_admin)
):
    funcionario = await _validar_colaborador_na_unidade_usuario(session, id, user_info)
    if not user_info.get("is_admin"):
        allowed_uorgs = {int(u) for u in (user_info.get("uorg_ids") or [])}
        lotacoes = funcionario.lotacoes or []
        target_lot = next((l for l in lotacoes if l.id == lotacao_id), None)
        if not target_lot:
            raise HTTPException(status_code=404, detail="Lotação não encontrada para este colaborador.")
        outras_ativas_na_unidade = [
            l for l in lotacoes
            if l.id != lotacao_id and l.data_fim is None and (
                (l.uorg_id is not None and int(l.uorg_id) in allowed_uorgs) or
                (getattr(l, "unidade_id", None) is not None and int(l.unidade_id) in allowed_uorgs)
            )
        ]
        if not outras_ativas_na_unidade:
            raise HTTPException(
                status_code=400,
                detail="Não é possível remover a única lotação ativa do colaborador na sua unidade. Apenas a DIVGP pode desvincular o profissional da unidade de origem."
            )
    return await FuncionarioController.remove_lotacao(session, id, lotacao_id)

# --- Routes for Ferias ---
@router.post("/{id}/ferias", response_model=FuncionarioFeriasResponse)
async def add_ferias(
    id: int,
    data: FuncionarioFeriasCreate,
    session: AsyncSession = Depends(get_app_db_session),
    user_info: dict = Depends(get_current_user_info)
):
    return await FuncionarioController.add_ferias(
        session, id, data.model_dump(), user_info["username"], user_info["groups"]
    )

@router.put("/{id}/ferias/{ferias_id}", response_model=FuncionarioFeriasResponse)
async def update_ferias(
    id: int,
    ferias_id: int,
    data: FuncionarioFeriasUpdate,
    session: AsyncSession = Depends(get_app_db_session),
    user_info: dict = Depends(get_current_user_info)
):
    return await FuncionarioController.update_ferias(
        session, id, ferias_id, data.model_dump(), user_info["username"], user_info["groups"]
    )

@router.delete("/{id}/ferias/{ferias_id}")
async def remove_ferias(
    id: int,
    ferias_id: int,
    session: AsyncSession = Depends(get_app_db_session),
    user_info: dict = Depends(get_current_user_info)
):
    return await FuncionarioController.remove_ferias(
        session, id, ferias_id, user_info["username"], user_info["groups"]
    )

@router.post("/importar-onedrive")
async def importar_onedrive(
    session: AsyncSession = Depends(get_app_db_session),
    user_info: dict = Depends(require_divgp_or_admin)
):
    import os
    from src.helpers.funcionario_importer import FuncionarioImporter

    onedrive_path = r"C:\Users\marcio.gomes.1\OneDrive - EBSERH\Documentos(1)\Arquivo de importação para o aplicativo de escala.xlsx"
    local_path = r"c:\Users\marcio.gomes.1\.gemini\antigravity-ide\scratch\appgrade\importacao_escala.xlsx"
    
    file_to_use = onedrive_path if os.path.exists(onedrive_path) else local_path
    if not os.path.exists(file_to_use):
        raise HTTPException(status_code=400, detail="Arquivo Excel não encontrado no caminho especificado.")

    return await FuncionarioImporter.import_from_excel(
        session=session,
        file_path_or_bytes=file_to_use,
        login=user_info["username"],
        sheet_target="Relação nominal trabalhador"
    )

