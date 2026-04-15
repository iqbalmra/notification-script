import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import config
import threading
import time
import os

try:
    from playsound import playsound
except ImportError:
    print("playsound not installed, sound notifications disabled.")
    playsound = None

try:
    from pynput import mouse
except ImportError:
    print("pynput not installed. Mouse detection disabled.")
    mouse = None

class Notifier:
    def __init__(self):
        self.sound_file = "alert.mp3" # User should ensure this file exists or change it
        self.stop_sound = False
        self.mouse_listener = None

    def _play_sound_loop(self):
        """Plays sound repeatedly until stop_sound is True."""
        print("[ALERT] Playing sound... Move mouse to stop.")
        while not self.stop_sound:
            success = False
            if os.path.exists(self.sound_file):
                # Try playsound first
                if playsound:
                    try:
                        playsound(self.sound_file)
                        success = True
                    except Exception:
                        pass # Squelch error to try fallbacks
                
                # Fallback to system players if playsound failed or not available
                if not success:
                    # Linux/MacOS system players
                    # paplay (PulseAudio - most common on Linux desktop)
                    # mpg123 (Lightweight command line)
                    # ffplay (FFmpeg)
                    # afplay (MacOS)
                    players = ["paplay", "mpg123", "ffplay -nodisp -autoexit -hide_banner", "afplay", "aplay"]
                    for player in players:
                        try:
                            # Run attempting to silence output
                            res = os.system(f"{player} '{self.sound_file}' >/dev/null 2>&1")
                            if res == 0:
                                success = True
                                break
                        except:
                            continue
            
            if not success:
                print('\a') # System beep as last resort
                time.sleep(1)
            
            time.sleep(0.5) # Gap between loops

    def send_email(self, subject, body):
        """Sends an email notification."""
        if not config.EMAIL_SENDER or not config.EMAIL_PASSWORD or not config.EMAIL_RECEIVER:
            # Silent return to avoid spamming logs if not configured
            return

        print(f"[NOTIFY] Sending email: {subject}")
        try:
            msg = MIMEMultipart()
            msg['From'] = config.EMAIL_SENDER
            msg['To'] = config.EMAIL_RECEIVER
            msg['Subject'] = subject

            msg.attach(MIMEText(body, 'plain'))

            server = smtplib.SMTP(config.SMTP_SERVER, config.SMTP_PORT)
            server.starttls()
            server.login(config.EMAIL_SENDER, config.EMAIL_PASSWORD)
            text = msg.as_string()
            server.sendmail(config.EMAIL_SENDER, config.EMAIL_RECEIVER, text)
            server.quit()
            print("[NOTIFY] Email sent successfully.")
        except Exception as e:
            print(f"[ERROR] Failed to send email: {e}")

    def start_sound_loop(self):
        """Starts the sound loop in a non-blocking thread."""
        self.stop_sound = False
        self.user_active = False # Flag to track if user moved mouse
        
        # Start sound thread
        sound_thread = threading.Thread(target=self._play_sound_loop)
        sound_thread.daemon = True
        sound_thread.start()

        # Start mouse listener in background
        if mouse:
            self.listener = mouse.Listener(on_move=self._on_move)
            self.listener.start()

    def _on_move(self, x, y):
        """Callback for mouse movement."""
        # Stop sound on any movement
        self.stop_sound = True
        self.user_active = True
        return False # Stop listener

    def alert(self, project_name):
        """Triggers notifications."""
        self.send_email(
            subject=f"New DataAnnotation Project: {project_name}",
            body=f"A new project '{project_name}' has been detected! Check it out immediately."
        )
        self.start_sound_loop()

    def wait_for_user_activity(self, timeout_seconds):
        """
        Waits for user activity (mouse move) for up to timeout_seconds.
        Returns True if user moved mouse, False if timeout reached.
        """
        start_time = time.time()
        while time.time() - start_time < timeout_seconds:
            if self.user_active:
                return True
            time.sleep(0.5)
        return False

if __name__ == "__main__":
    n = Notifier()
    print("Testing alert... move mouse to stop.")
    n.alert("Test Project")
