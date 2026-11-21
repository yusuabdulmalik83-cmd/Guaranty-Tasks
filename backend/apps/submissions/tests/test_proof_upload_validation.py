import sys
from unittest.mock import MagicMock, patch

import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile

from apps.submissions.models import MAX_PROOF_FILE_SIZE, validate_proof_file

# A real PNG signature — enough for a (real or mocked) sniffer to
# correctly identify it as image/png without needing a fully valid body.
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32


def _with_mocked_magic(detected_mime: str):
    """`import magic` inside validate_proof_file is a *local* import, so
    patching `apps.submissions.models.magic` (a module-level attribute)
    would do nothing — the function's local `import magic` statement
    would still hit the real import machinery regardless. The correct way
    to intercept a local import is to seed `sys.modules['magic']` with a
    fake module object; Python's import statement checks `sys.modules`
    first and, finding it there, binds the name to that object directly
    without re-running any real import logic.
    """
    fake_module = MagicMock()
    fake_module.from_buffer.return_value = detected_mime
    return patch.dict(sys.modules, {"magic": fake_module})


def test_oversized_file_is_rejected():
    big_file = SimpleUploadedFile(
        "proof.png", PNG_SIGNATURE + b"0" * (MAX_PROOF_FILE_SIZE + 1), content_type="image/png"
    )
    with pytest.raises(ValidationError, match="5MB"):
        validate_proof_file(big_file)


def test_file_at_exactly_the_size_limit_passes_the_size_check():
    """Isolates the size boundary only — content-type checking is a
    separate concern covered by the other tests below.
    """
    with _with_mocked_magic("image/png"):
        exact_size_file = SimpleUploadedFile(
            "proof.png", PNG_SIGNATURE + b"0" * (MAX_PROOF_FILE_SIZE - len(PNG_SIGNATURE)), content_type="image/png"
        )
        validate_proof_file(exact_size_file)  # does not raise


def test_real_content_sniffing_accepts_a_genuine_png():
    with _with_mocked_magic("image/png"):
        valid_file = SimpleUploadedFile("proof.png", PNG_SIGNATURE, content_type="image/png")
        validate_proof_file(valid_file)  # does not raise


def test_real_content_sniffing_rejects_a_disguised_executable():
    """The whole point of sniffing real content instead of trusting the
    extension: a file named `proof.png` whose actual bytes are something
    else entirely must still be rejected.
    """
    with _with_mocked_magic("application/x-executable"):
        disguised_file = SimpleUploadedFile("proof.png", b"MZ\x90\x00fake-exe-header", content_type="image/png")
        with pytest.raises(ValidationError, match="Unsupported proof file type"):
            validate_proof_file(disguised_file)


def test_client_supplied_content_type_is_not_trusted_over_real_sniffing():
    """A client can set any Content-Type it wants on the upload — real
    sniffing must win over that claim, not just corroborate it.
    """
    with _with_mocked_magic("text/plain"):
        file_claiming_to_be_png = SimpleUploadedFile("proof.png", b"just plain text", content_type="image/png")
        with pytest.raises(ValidationError, match="Unsupported proof file type"):
            validate_proof_file(file_claiming_to_be_png)


def test_falls_back_to_client_content_type_when_libmagic_is_unavailable():
    """This sandbox has no libmagic installed, so `import magic` genuinely
    raises ImportError here — setting sys.modules['magic'] = None is the
    standard technique to force an import to fail even when the real
    package *is* installed elsewhere, so this fallback path is exercised
    deterministically regardless of environment.
    """
    with patch.dict(sys.modules, {"magic": None}):
        allowed_file = SimpleUploadedFile("proof.png", PNG_SIGNATURE, content_type="image/png")
        validate_proof_file(allowed_file)  # falls back to client content_type "image/png" — allowed

        disallowed_file = SimpleUploadedFile("proof.exe", b"whatever", content_type="application/x-msdownload")
        with pytest.raises(ValidationError, match="Unsupported proof file type"):
            validate_proof_file(disallowed_file)
