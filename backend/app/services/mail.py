import smtplib
import ssl
from email.message import EmailMessage

from app.config import Settings
from app.security.errors import EmailDeliveryError


def send_verification_email(
    recipient: str,
    code: str,
    purpose: str,
    settings: Settings,
) -> None:
    action = {"register": "注册", "login": "登录", "reset_password": "重置密码"}.get(purpose)
    if action is None:
        raise ValueError("Unsupported verification code purpose")

    expires_in = settings.verification_code_seconds
    expires_text = f"{expires_in // 60} 分钟" if expires_in % 60 == 0 else f"{expires_in} 秒"
    operation = (
        "您正在重置 RAG Agent 账号密码。"
        if purpose == "reset_password"
        else f"您正在{action} RAG Agent 账号。"
    )
    message = EmailMessage()
    message["Subject"] = f"RAG Agent {action}验证码"
    message["From"] = settings.qq_email
    message["To"] = recipient
    message.set_content(
        f"您好：\n\n"
        f"{operation}\n"
        f"验证码：{code}\n\n"
        f"验证码 {expires_text}内有效，请勿向他人泄露。\n"
        f"如果这不是您的操作，请忽略本邮件。\n"
    )

    try:
        if settings.qq_smtp_port == 465:
            with smtplib.SMTP_SSL(
                settings.qq_smtp_host,
                settings.qq_smtp_port,
                timeout=10,
                context=ssl.create_default_context(),
            ) as smtp:
                _send(smtp, message, settings)
        else:
            with smtplib.SMTP(settings.qq_smtp_host, settings.qq_smtp_port, timeout=10) as smtp:
                smtp.starttls(context=ssl.create_default_context())
                _send(smtp, message, settings)
    except (OSError, smtplib.SMTPException) as exc:
        raise EmailDeliveryError() from exc


def _send(smtp: smtplib.SMTP, message: EmailMessage, settings: Settings) -> None:
    smtp.login(settings.qq_email, settings.qq_email_auth_code)
    smtp.send_message(message, from_addr=settings.qq_email, to_addrs=[message["To"]])
