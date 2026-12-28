"""API comptes optionnels. Cookie opaque HttpOnly, historique privé par propriétaire."""
import re
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, Request, Response
from pydantic import BaseModel, ConfigDict, Field, field_validator
from app.config import settings
from app.services.accounts import AUTH_HOURS, DuplicateAccount, InvalidCredentials

router = APIRouter(prefix="/v1")
COOKIE = "medai_account"

class Credentials(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: str = Field(max_length=254)
    password: str = Field(min_length=12, max_length=128)

    @field_validator("email")
    @classmethod
    def validate_email(cls, value):
        value = value.strip().lower()
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", value):
            raise ValueError("Adresse invalide")
        return value

def require_action(request):
    # Les formulaires cross-site ne peuvent pas ajouter cet en-tête ; aucun CORS ouvert.
    if request.headers.get("X-MedAI-Action") != "1":
        raise HTTPException(403, "Action non autorisée")

def account_token(request):
    authorization = request.headers.get("authorization", "")
    if authorization:
        # Un jeton de compte explicite est prioritaire. Jamais de repli vers
        # le cookie si le jeton fourni est invalide.
        return authorization[7:] if authorization.startswith("Bearer ") else None
    return request.cookies.get(COOKIE)

def account(request, required=True):
    try:
        owner = request.app.state.accounts.identify(account_token(request))
    except Exception:
        raise HTTPException(503, "Compte indisponible ; le mode invité reste accessible")
    if required and not owner:
        raise HTTPException(401, "Connexion requise")
    return owner

def authenticate(request, response, credentials, register):
    require_action(request)
    store = request.app.state.accounts
    try:
        owner = (store.register if register else store.login)(credentials.email, credentials.password)
        store.revoke(account_token(request))
        if request.cookies.get(COOKIE) != account_token(request):
            store.revoke(request.cookies.get(COOKIE))
        token = store.issue(owner)
    except DuplicateAccount:
        raise HTTPException(409, "Impossible de créer ce compte")
    except InvalidCredentials:
        raise HTTPException(401, "Identifiants incorrects")
    except Exception:
        raise HTTPException(503, "Compte indisponible ; utilisez le mode invité")
    response.set_cookie(COOKIE, token, max_age=AUTH_HOURS*3600, httponly=True, samesite="strict",
                        secure=settings.APP_ENV != "development" or request.url.scheme == "https", path="/v1")
    return {"email": owner["email"], "account_token": token, "token_type": "Bearer", "expires_in": AUTH_HOURS*3600}

@router.post("/accounts/register", status_code=201)
def register(body: Credentials, request: Request, response: Response):
    return authenticate(request, response, body, True)

@router.post("/accounts/login")
def login(body: Credentials, request: Request, response: Response):
    return authenticate(request, response, body, False)

@router.get("/accounts/me")
def me(request: Request):
    return {"email": account(request)["email"]}

@router.post("/accounts/logout", status_code=204)
def logout(request: Request, response: Response):
    require_action(request)
    try:
        request.app.state.accounts.revoke(account_token(request))
        if request.cookies.get(COOKIE) != account_token(request):
            request.app.state.accounts.revoke(request.cookies.get(COOKIE))
    except Exception:
        raise HTTPException(503, "Déconnexion indisponible ; réessayez")
    response.delete_cookie(COOKIE, path="/v1", httponly=True, samesite="strict")
    response.status_code = 204
    return response

@router.get("/history")
def list_history(request: Request):
    owner = account(request)
    return request.app.state.accounts.list(owner["id"])

def archive_id(value):
    try:
        return str(UUID(value))
    except ValueError:
        raise HTTPException(404, "Conversation introuvable")

@router.get("/history/{sid}")
def history_detail(sid: str, request: Request):
    owner = account(request)
    result = request.app.state.accounts.detail(owner["id"], archive_id(sid))
    if result is None:
        raise HTTPException(404, "Conversation introuvable")
    return result

@router.delete("/history/{sid}", status_code=204)
def delete_history(sid: str, request: Request):
    require_action(request)
    owner = account(request)
    if not request.app.state.accounts.remove(owner["id"], archive_id(sid)):
        raise HTTPException(404, "Conversation introuvable")

class DownloadRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")
    filename: str = Field(pattern=r"^MedAI-bilan-[0-9]{8}-[0-9]{6}-[a-f0-9]{12}\.pdf$", max_length=80)

@router.get("/reports/history")
def list_report_history(request: Request, limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0)):
    owner = account(request)
    return request.app.state.accounts.list_report_downloads(owner["id"], limit, offset)

@router.post("/reports/history", status_code=201)
def record_report_history(body: DownloadRecord, request: Request):
    require_action(request)
    owner = account(request)
    return request.app.state.accounts.record_report_download(owner["id"], body.filename)

@router.delete("/reports/history/{id}", status_code=204)
def delete_report_history(id: str, request: Request):
    require_action(request)
    owner = account(request)
    try:
        rid = str(UUID(id))
    except ValueError:
        raise HTTPException(404, "Bilan introuvable")
    if not request.app.state.accounts.remove_report_download(owner["id"], rid):
        raise HTTPException(404, "Bilan introuvable")

@router.get("/reports/history/{id}/pdf")
def read_saved_report(id: str, request: Request):
    from app.services.report_response import pdf_response
    owner = account(request)
    try:
        identifier = str(UUID(id))
    except ValueError:
        raise HTTPException(404, "Bilan introuvable")
    try:
        report = request.app.state.accounts.read_report_pdf(owner["id"],identifier)
    except Exception:
        raise HTTPException(503, "Copie du bilan indisponible")
    if report is None:
        raise HTTPException(404, "PDF introuvable")
    return pdf_response(*report)
