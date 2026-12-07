"""
Code Sandbox API - Local subprocess execution with resource limits.
Supports: Python, JavaScript (Node.js)

SECURITY NOTES:
- Only authenticated users can execute code.
- bash/shell execution is intentionally NOT supported — it would allow
  arbitrary OS commands on the host. To add safe shell-level execution,
  use a proper container sandbox (e.g., nsjail, gVisor, Firecracker).
- No memory limit is enforced at the OS level here. For production,
  run this service inside a container with cgroup memory/CPU limits.
- No network isolation is applied here. For production, run inside a
  network-isolated container that blocks outbound traffic.
"""

import subprocess
import tempfile
import os
from rest_framework.views import APIView
from rest_framework.response import Response
from django.conf import settings
from rest_framework.permissions import BasePermission, IsAuthenticated
from rest_framework import status

from services import entitlements


class SandboxAccess(BasePermission):
    """Signed-in users; staff or superusers only while SANDBOX_STAFF_ONLY is on."""

    message = {"error": "Code running is turned off for now.", "code": "sandbox_staff_only"}

    def has_permission(self, request, view):
        user = request.user
        if not (user and user.is_authenticated):
            return False
        if getattr(settings, "SANDBOX_STAFF_ONLY", True):
            return bool(user.is_staff or user.is_superuser)
        return True

# Language configs: command template + file extension
# NOTE: bash is deliberately excluded — shell execution is unsafe without
# OS-level isolation (cgroups / seccomp / namespaces).
SUPPORTED_LANGUAGES = {
    "python": {
        "cmd": ["python3", "{file}"],
        "ext": ".py",
        "version": "3.12",
    },
    "javascript": {
        "cmd": ["node", "{file}"],
        "ext": ".js",
        "version": "22.x",
    },
}

MAX_TIMEOUT = 10  # seconds
MAX_OUTPUT = 10000  # chars


class ExecuteCodeView(APIView):
    """Execute code in a sandboxed subprocess."""

    permission_classes = [SandboxAccess]

    def post(self, request):
        code = request.data.get("code", "")
        language = request.data.get("language", "python").lower()
        stdin_input = request.data.get("stdin", "")

        if not code.strip():
            return Response(
                {"error": "No code provided"}, status=status.HTTP_400_BAD_REQUEST
            )

        if language not in SUPPORTED_LANGUAGES:
            return Response(
                {
                    "error": f"Unsupported language: {language}",
                    "supported": list(SUPPORTED_LANGUAGES.keys()),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # P13B-S2-T05: labs.code is a yes/no grant. Flag entitlements.enforce off (default) does nothing; on, 402 when not granted.
        entitlements.enforce(request.user, "labs.code")

        lang_config = SUPPORTED_LANGUAGES[language]
        filepath = None

        try:
            # Use platform-appropriate temp directory (fixes Windows + restricted envs)
            with tempfile.NamedTemporaryFile(
                mode="w",
                suffix=lang_config["ext"],
                prefix="sandbox_",
                dir=tempfile.gettempdir(),
                delete=False,
            ) as f:
                f.write(code)
                filepath = f.name

            # Build command
            cmd = [part.replace("{file}", filepath) for part in lang_config["cmd"]]

            # Minimal env — don't inherit full process environment
            env = {
                "PYTHONDONTWRITEBYTECODE": "1",
                "PATH": os.environ.get("PATH", ""),
            }

            result = subprocess.run(
                cmd,
                input=stdin_input,
                capture_output=True,
                text=True,
                timeout=MAX_TIMEOUT,
                env=env,
                cwd=tempfile.gettempdir(),
            )

            stdout = result.stdout[:MAX_OUTPUT]
            stderr = result.stderr[:MAX_OUTPUT]

            return Response({
                "output": stdout,
                "stderr": stderr,
                "exit_code": result.returncode,
                "compile_output": "",
                "language": language,
                "version": lang_config["version"],
            })

        except subprocess.TimeoutExpired:
            return Response({
                "output": "",
                "stderr": f"Execution timed out ({MAX_TIMEOUT}s limit)",
                "exit_code": 124,
                "compile_output": "",
                "language": language,
                "version": lang_config["version"],
            })
        except Exception as e:
            return Response(
                {"error": f"Execution error: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        finally:
            if filepath:
                try:
                    os.unlink(filepath)
                except OSError:
                    pass


class SupportedLanguagesView(APIView):
    """List supported languages for the code sandbox."""

    permission_classes = [SandboxAccess]

    def get(self, request):
        languages = [
            {"id": key, "name": key.title(), "version": val["version"]}
            for key, val in SUPPORTED_LANGUAGES.items()
        ]
        return Response({"languages": languages})
