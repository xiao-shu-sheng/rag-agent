from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import Response
from uuid import UUID
from pathlib import Path
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database.models import User
from app.database.postgres import get_db
from app.database.voice import VoiceRecording
from app.services.speech import SpeechError, transcribe

router = APIRouter(prefix="/api/voice", tags=["voice"])


@router.get("/recordings/{recording_id}")
def play_voice(recording_id: UUID, user: User = Depends(get_current_user),
               db: Session = Depends(get_db)):
    recording = db.get(VoiceRecording, recording_id)
    if recording is None or recording.user_id != user.id:
        raise HTTPException(404, "录音不存在")
    return Response(recording.content, media_type=recording.media_type,
                    headers={"Cache-Control": "no-store"})


@router.post("/recordings", status_code=201)
def upload_voice(file: UploadFile = File(...), user: User = Depends(get_current_user),
                 db: Session = Depends(get_db)):
    extension = Path(file.filename or "").suffix.lower().lstrip(".")
    types = {"webm": "audio/webm", "mp4": "audio/mp4", "m4a": "audio/mp4",
             "wav": "audio/wav", "ogg": "audio/ogg", "mp3": "audio/mpeg",
             "mpeg": "audio/mpeg", "mpga": "audio/mpeg", "flac": "audio/flac"}
    if extension not in types:
        raise HTTPException(400, "不支持的录音格式")
    content = file.file.read(10 * 1024 * 1024 + 1)
    if not content or len(content) > 10 * 1024 * 1024:
        raise HTTPException(400, "录音为空或超过 10 MB")
    recording = VoiceRecording(user_id=user.id, media_type=types[extension], content=content)
    db.add(recording)
    db.commit()
    try:
        recording.transcript = transcribe(content)
    except SpeechError as exc:
        raise HTTPException(exc.status, str(exc)) from exc
    db.commit()
    return {"id": str(recording.id), "text": recording.transcript}
