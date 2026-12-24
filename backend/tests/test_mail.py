import smtplib
import unittest
from unittest.mock import patch

from app.config import Settings
from app.security.errors import EmailDeliveryError
from app.services.mail import send_verification_email


class VerificationEmailTests(unittest.TestCase):
    def setUp(self) -> None:
        self.settings = Settings(
            postgres_uri="sqlite://",
            jwt_secret="test-secret-key-with-32-characters-min",
            qq_email="sender@qq.com",
            qq_email_auth_code="test-auth-code",
            qq_smtp_host="smtp.qq.com",
            qq_smtp_port=465,
        )

    @patch("app.services.mail.smtplib.SMTP_SSL")
    def test_registration_code_is_sent_over_ssl(self, smtp_class) -> None:
        smtp = smtp_class.return_value.__enter__.return_value

        send_verification_email("user@example.com", "123456", "register", self.settings)

        smtp_class.assert_called_once()
        self.assertEqual(smtp_class.call_args.args[:2], ("smtp.qq.com", 465))
        smtp.login.assert_called_once_with("sender@qq.com", "test-auth-code")
        message = smtp.send_message.call_args.args[0]
        self.assertEqual(message["From"], "sender@qq.com")
        self.assertEqual(message["To"], "user@example.com")
        self.assertIn("注册验证码", message["Subject"])
        self.assertIn("123456", message.get_content())
        self.assertIn("5 分钟", message.get_content())
        self.assertEqual(
            smtp.send_message.call_args.kwargs["to_addrs"],
            ["user@example.com"],
        )

    @patch("app.services.mail.smtplib.SMTP")
    def test_login_code_supports_starttls(self, smtp_class) -> None:
        smtp = smtp_class.return_value.__enter__.return_value
        settings = self.settings.model_copy(update={"qq_smtp_port": 587})

        send_verification_email("bound@example.com", "654321", "login", settings)

        smtp.starttls.assert_called_once()
        message = smtp.send_message.call_args.args[0]
        self.assertEqual(message["To"], "bound@example.com")
        self.assertIn("登录验证码", message["Subject"])
        self.assertIn("654321", message.get_content())

    @patch("app.services.mail.smtplib.SMTP_SSL")
    def test_reset_password_code_explains_the_operation(self, smtp_class) -> None:
        smtp = smtp_class.return_value.__enter__.return_value

        send_verification_email("bound@example.com", "246810", "reset_password", self.settings)

        message = smtp.send_message.call_args.args[0]
        self.assertIn("重置密码验证码", message["Subject"])
        self.assertIn("您正在重置 RAG Agent 账号密码。", message.get_content())
        self.assertIn("246810", message.get_content())

    @patch("app.services.mail.smtplib.SMTP_SSL")
    def test_smtp_failure_is_not_exposed_to_the_client(self, smtp_class) -> None:
        smtp_class.side_effect = smtplib.SMTPException("connection failed")

        with self.assertRaises(EmailDeliveryError) as error:
            send_verification_email("user@example.com", "123456", "register", self.settings)

        self.assertEqual(error.exception.status_code, 502)
        self.assertEqual(error.exception.detail, "验证码邮件发送失败，请稍后重试")
        self.assertNotIn(self.settings.qq_email_auth_code, error.exception.detail)


if __name__ == "__main__":
    unittest.main()
