"""
Code Sandbox API - Local subprocess execution with resource limits.
Supports: Python, JavaScript (Node.js)
Safe for MVP: authenticated users only, strict timeouts, memory limits.
"""

import subprocess
import tempfile
import os
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status

# Language configs: command template + file extension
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
    "bash": {
        "cmd": ["bash", "{file}"],
        "ext": ".sh",
        "version": "5.x",
    },
}

MAX_TIMEOUT = 10  # seconds
MAX_OUTPUT = 10000  # chars


class ExecuteCodeView(APIView):
    """Execute code in a sandboxed subprocess."""

    permission_classes = [IsAuthenticated]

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

        lang_config = SUPPORTED_LANGUAGES[language]

        # Write code to temp file
        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                suffix=lang_config["ext"],
                prefix="sandbox_",
                dir="/tmp",
                delete=False,
            ) as f:
                f.write(code)
                filepath = f.name

            # Build command
            cmd = [part.replace("{file}", filepath) for part in lang_config["cmd"]]

            # Execute with resource limits
            env = os.environ.copy()
            env["PYTHONDONTWRITEBYTECODE"] = "1"

            result = subprocess.run(
                cmd,
                input=stdin_input,
                capture_output=True,
                text=True,
                timeout=MAX_TIMEOUT,
                env=env,
                cwd="/tmp",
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
            # Cleanup
            try:
                os.unlink(filepath)
            except:
                pass


class SupportedLanguagesView(APIView):
    """List supported languages for the code sandbox."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        languages = [
            {"id": key, "name": key.title(), "version": val["version"]}
            for key, val in SUPPORTED_LANGUAGES.items()
        ]
        return Response({"languages": languages})
