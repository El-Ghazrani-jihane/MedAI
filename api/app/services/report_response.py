"""Réponse binaire privée avec nom UTF-8 compatible avec les navigateurs."""
from urllib.parse import quote
from fastapi.responses import Response

def pdf_response(filename, content, *, archive=None, report_id=None):
    headers = {"Content-Disposition": "attachment; filename=\"MedAI - Bilan.pdf\"; filename*=UTF-8''"+quote(filename,safe=""),
               "Cache-Control":"no-store","Pragma":"no-cache"}
    if archive is not None:
        headers["X-MedAI-Archive"]=archive
    if report_id is not None:
        headers["X-MedAI-Report-Id"]=report_id
    return Response(content,media_type="application/pdf",headers=headers)
