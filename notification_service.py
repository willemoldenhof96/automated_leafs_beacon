import os
import subprocess

class NotificationService:

    def show_goal_notification(self):
        try:
            env = os.environ.copy()
            env["DISPLAY"] = ":0"
            env["NO_AT_BRIDGE"] = "1"

            subprocess.Popen([
                "zenity",
                "--info",
                "--title=GO LEAFS GO!",
                "--text=LEAFS GOAL!"
            ], env=env)

        except OSError as ex:
            print("Notification failed: {}".format(ex))