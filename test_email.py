from notifier import Notifier
import config

print(" Testing Email Configuration...")
print(f"SMTP Server: {config.SMTP_SERVER}:{config.SMTP_PORT}")
print(f"Sender: {config.EMAIL_SENDER}")
print(f"Receiver: {config.EMAIL_RECEIVER}")

if not config.EMAIL_SENDER or "your_email" in config.EMAIL_SENDER:
    print("\n[ERROR] Please configure your .env file with real credentials first!")
else:
    n = Notifier()
    print("\nSending test email...")
    n.send_email("Test Email from DataAnnotation Bot", "This is a test email to verify your SMTP settings.")
    print("Done. Check your inbox.")
