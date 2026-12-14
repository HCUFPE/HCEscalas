from fastapi import APIRouter, Depends, HTTPException, Security
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional
from pydantic import BaseModel, ConfigDict
from datetime import datetime

from src.resources.database import get_app_db_session
from src.auth.auth import auth_handler
from src.controllers.gerencia_controller import GerenciaController

router = APIRouter(
    prefix="/api/gerencias",
    tags=["Gerências & Controle de Acesso"],
    dependencies=[Depends(auth_handler.decode_token)]
)

security = HTTPBearer()

async def get_current_user_info(
    credentials: HTTPAuthorizationCredentials = Security(security),
    session: AsyncSession = Depends(get_app_db_session)
):
    token = credentials.credentials
    payload = auth_handler.decode_token(token)
    username = payload.get("sub") or payload.get("username") or ""
    groups = payload.get("groups", []) or []
    scope = await GerenciaController.get_my_scope(session, username, groups)
    is_admin = bool(scope.get("is_admin") or scope.get("nivel") in ("DIVGP_ADMIN", "DIGP_ADMIN"))
    is_system_admin = bool(scope.get("is_system_admin"))
    return {
        "username": username,
        "groups": groups,
        "is_admin": is_admin,
        "is_system_admin": is_system_admin,
        "nivel": scope.get("nivel"),
        "uorg_ids": scope.get("uorg_ids") or [],
        "posto_ids": scope.get("posto_ids") or []
    }


async def require_divgp_or_admin(
    user_info: dict = Depends(get_current_user_info)
) -> dict:
    """
    Restringe a operação exclusivamente a usuários com perfil DIVGP ou Administrador do sistema.
    """
    if not user_info.get("is_admin"):
        raise HTTPException(
            status_code=403,
            detail="Acesso negado: esta operação é restrita à DIVGP e Administradores do sistema."
        )
    return user_info


async def require_uorg_or_admin(
    user_info: dict = Depends(get_current_user_info)
) -> dict:
    """
    Permite acesso apenas a DIVGP/Admin ou Chefes de Unidade Organizacional (UORG/UNIDADE/SETOR).
    Bloqueia Chefes de Posto de Serviço (POSTO) e Colaboradores comuns.
    """
    if user_info.get("is_admin"):
        return user_info
    nivel = (user_info.get("nivel") or "").upper()
    if nivel == "POSTO":
        raise HTTPException(
            status_code=403,
            detail="Acesso negado: Chefes de Posto de Serviço não possuem permissão para gerenciar Unidades Organizacionais, Postos de Serviço ou Colaboradores."
        )
    if nivel not in ("UORG", "UNIDADE", "SETOR") or not user_info.get("uorg_ids"):
        raise HTTPException(
            status_code=403,
            detail="Acesso negado: permissão restrita a Chefes de Unidade Organizacional, DIVGP ou Administradores."
        )
    return user_info


async def require_non_posto_user(
    user_info: dict = Depends(get_current_user_info)
) -> dict:
    """
    Bloqueia operações de gestão de Unidades Organizacionais, Postos de Serviço e Colaboradores
    para usuários cujo perfil exclusivo é Chefe/Supervisor de Posto de Serviço (nivel='POSTO').
    """
    if not user_info.get("is_admin") and (user_info.get("nivel") or "").upper() == "POSTO":
        raise HTTPException(
            status_code=403,
            detail="Acesso negado: Chefes de Posto de Serviço não possuem permissão para gerenciar Unidades Organizacionais, Postos de Serviço ou Colaboradores."
        )
    return user_info

# Pydantic Schemas
class UorgSimple(BaseModel):
    id: int
    codigo: Optional[str] = None
    sigla: Optional[str] = None
    nome: str
    model_config = ConfigDict(from_attributes=True)

class PostoSimple(BaseModel):
    id: int
    nome: str
    uorg: Optional[UorgSimple] = None
    model_config = ConfigDict(from_attributes=True)

class GerenciaCreate(BaseModel):
    usuario: str
    nome: str
    nivel: str # DIVGP_ADMIN, UORG, POSTO
    uorg_id: Optional[int] = None
    unidade_id: Optional[int] = None # compatibilidade
    setor_id: Optional[int] = None # compatibilidade
    posto_id: Optional[int] = None
    ativo: bool = True

class GerenciaUpdate(BaseModel):
    usuario: Optional[str] = None
    nome: Optional[str] = None
    nivel: Optional[str] = None
    uorg_id: Optional[int] = None
    unidade_id: Optional[int] = None
    setor_id: Optional[int] = None
    posto_id: Optional[int] = None
    ativo: Optional[bool] = None

class GerenciaResponse(BaseModel):
    id: int
    usuario: str
    nome: str
    nivel: str
    uorg_id: Optional[int] = None
    unidade_id: Optional[int] = None
    setor_id: Optional[int] = None
    posto_id: Optional[int] = None
    ativo: bool
    login: str
    data_alteracao: Optional[datetime] = None
    
    uorg: Optional[UorgSimple] = None
    unidade: Optional[UorgSimple] = None # compatibilidade
    setor: Optional[UorgSimple] = None # compatibilidade
    posto: Optional[PostoSimple] = None

    model_config = ConfigDict(from_attributes=True)

class UserScopeResponse(BaseModel):
    usuario: str
    is_admin: bool
    nivel: str
    descricao_escopo: str
    uorg_ids: Optional[List[int]] = None
    unidade_ids: Optional[List[int]] = None
    setor_ids: Optional[List[int]] = None
    posto_ids: Optional[List[int]] = None

@router.get("/me", response_model=UserScopeResponse)
async def get_my_scope(
    session: AsyncSession = Depends(get_app_db_session),
    user_info: dict = Depends(get_current_user_info)
):
    """
    Retorna o escopo hierárquico e as UORGs autorizadas para o usuário logado.
    """
    return await GerenciaController.get_my_scope(session, user_info["username"], user_info["groups"])

@router.get("", response_model=List[GerenciaResponse])
async def list_gerencias(
    nivel: Optional[str] = None,
    uorg_id: Optional[int] = None,
    apenas_ativos: bool = False,
    session: AsyncSession = Depends(get_app_db_session),
    user_info: dict = Depends(get_current_user_info)
):
    """
    Lista todas as atribuições de gerência (Restrito a DIVGP / Administradores).
    """
    if not user_info.get("is_admin"):
        raise HTTPException(status_code=403, detail="Acesso restrito à DIVGP e Administradores do sistema.")
    return await GerenciaController.get_all(session, nivel, uorg_id, apenas_ativos)

@router.get("/{id}", response_model=GerenciaResponse)
async def get_gerencia(
    id: int,
    session: AsyncSession = Depends(get_app_db_session),
    user_info: dict = Depends(get_current_user_info)
):
    if not user_info.get("is_admin"):
        raise HTTPException(status_code=403, detail="Acesso restrito à DIVGP e Administradores do sistema.")
    return await GerenciaController.get_by_id(session, id)

@router.post("", response_model=GerenciaResponse)
async def create_gerencia(
    data: GerenciaCreate,
    session: AsyncSession = Depends(get_app_db_session),
    user_info: dict = Depends(get_current_user_info)
):
    try:
        return await GerenciaController.create(session, data.model_dump(), user_info["username"], user_info["is_admin"])
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Erro interno ao criar gerência: {str(e)}")

@router.put("/{id}", response_model=GerenciaResponse)
async def update_gerencia(
    id: int,
    data: GerenciaUpdate,
    session: AsyncSession = Depends(get_app_db_session),
    user_info: dict = Depends(get_current_user_info)
):
    try:
        return await GerenciaController.update(session, id, data.model_dump(exclude_unset=True), user_info["username"], user_info["is_admin"])
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Erro interno ao atualizar gerência: {str(e)}")

@router.delete("/{id}")
async def delete_gerencia(
    id: int,
    session: AsyncSession = Depends(get_app_db_session),
    user_info: dict = Depends(get_current_user_info)
):
    return await GerenciaController.delete(session, id, user_info["is_admin"])
