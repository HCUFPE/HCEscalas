from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel, ConfigDict
from src.resources.database import get_app_db_session
from src.controllers.posto_controller import PostoController
from src.providers.posto_provider import PostoProvider
from src.auth.auth import auth_handler
from src.routers.gerencia import require_divgp_or_admin, require_uorg_or_admin

router = APIRouter(
    prefix="/api/postos",
    tags=["Postos de Serviço"],
    dependencies=[Depends(auth_handler.decode_token)]
)

class UorgSimpleResponse(BaseModel):
    id: int
    codigo: Optional[str] = None
    sigla: Optional[str] = None
    nome: str
    uorg_pai_id: Optional[int] = None
    model_config = ConfigDict(from_attributes=True)

class PostoBase(BaseModel):
    nome: str
    uorg_id: Optional[int] = None
    unidade_id: Optional[int] = None

class PostoCreate(BaseModel):
    nome: str
    uorg_id: Optional[int] = None
    unidade_id: Optional[int] = None

class PostoUpdate(BaseModel):
    nome: Optional[str] = None
    uorg_id: Optional[int] = None
    unidade_id: Optional[int] = None

class PostoResponse(BaseModel):
    id: int
    nome: str
    uorg_id: Optional[int] = None
    unidade_id: Optional[int] = None
    login: Optional[str] = ""
    data_alteracao: Optional[datetime] = None
    uorg: Optional[UorgSimpleResponse] = None
    model_config = ConfigDict(from_attributes=True)

@router.get("", response_model=List[PostoResponse])
async def get_all_postos(session: AsyncSession = Depends(get_app_db_session)):
    return await PostoController.get_all(session)

@router.get("/uorg/{uorg_id}", response_model=List[PostoResponse])
async def get_postos_by_uorg(uorg_id: int, session: AsyncSession = Depends(get_app_db_session)):
    return await PostoController.get_by_uorg(session, uorg_id)

@router.post("", response_model=PostoResponse)
async def create_posto(
    data: PostoCreate, 
    session: AsyncSession = Depends(get_app_db_session),
    user_info: dict = Depends(require_uorg_or_admin)
):
    if not user_info.get("is_admin"):
        allowed_uorgs = {int(u) for u in (user_info.get("uorg_ids") or [])}
        target_uorg_id = data.uorg_id or data.unidade_id
        if not target_uorg_id or int(target_uorg_id) not in allowed_uorgs:
            raise HTTPException(
                status_code=403,
                detail="Acesso negado: o Chefe de Unidade só pode cadastrar postos de serviço para a sua própria unidade organizacional."
            )
    return await PostoController.create(session, data.model_dump(), user_info["username"])

@router.put("/{id}", response_model=PostoResponse)
async def update_posto(
    id: int, 
    data: PostoUpdate, 
    session: AsyncSession = Depends(get_app_db_session),
    user_info: dict = Depends(require_uorg_or_admin)
):
    if not user_info.get("is_admin"):
        allowed_uorgs = {int(u) for u in (user_info.get("uorg_ids") or [])}
        posto = await PostoProvider.get_by_id(session, id)
        if not posto:
            raise HTTPException(status_code=404, detail="Posto não encontrado.")
        current_uorg_id = posto.uorg_id or posto.unidade_id
        if not current_uorg_id or int(current_uorg_id) not in allowed_uorgs:
            raise HTTPException(
                status_code=403,
                detail="Acesso negado: o Chefe de Unidade só pode editar postos de serviço da sua própria unidade organizacional."
            )
        new_uorg_id = data.uorg_id or data.unidade_id
        if new_uorg_id is not None and int(new_uorg_id) not in allowed_uorgs:
            raise HTTPException(
                status_code=403,
                detail="Acesso negado: o Chefe de Unidade não pode vincular um posto de serviço a outra unidade organizacional."
            )
    return await PostoController.update(session, id, data.model_dump(exclude_unset=True), user_info["username"])

@router.delete("/all")
async def delete_all_postos(
    session: AsyncSession = Depends(get_app_db_session),
    user_info: dict = Depends(require_divgp_or_admin)
):
    """
    Remove todos os postos de serviço cadastrados (exclusivo DIVGP/Admin).
    """
    return await PostoController.delete_all(session, user_info["username"])


@router.delete("/{id}")
async def delete_posto(
    id: int, 
    session: AsyncSession = Depends(get_app_db_session),
    user_info: dict = Depends(require_uorg_or_admin)
):
    if not user_info.get("is_admin"):
        allowed_uorgs = {int(u) for u in (user_info.get("uorg_ids") or [])}
        posto = await PostoProvider.get_by_id(session, id)
        if not posto:
            raise HTTPException(status_code=404, detail="Posto não encontrado.")
        current_uorg_id = posto.uorg_id or posto.unidade_id
        if not current_uorg_id or int(current_uorg_id) not in allowed_uorgs:
            raise HTTPException(
                status_code=403,
                detail="Acesso negado: o Chefe de Unidade só pode excluir postos de serviço da sua própria unidade organizacional."
            )
    return await PostoController.delete(session, id)
