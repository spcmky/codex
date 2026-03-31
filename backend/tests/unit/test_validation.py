from codex.security.validation import sanitize_filename, validate_upload


def test_valid_pdf() -> None:
    result = validate_upload("test.pdf", "application/pdf", 1024)
    assert result.valid is True
    assert result.error is None


def test_file_too_large() -> None:
    result = validate_upload("big.pdf", "application/pdf", 100 * 1024 * 1024)
    assert result.valid is False
    assert "maximum size" in (result.error or "")


def test_wrong_mime_type() -> None:
    result = validate_upload("test.pdf", "text/plain", 1024)
    assert result.valid is False
    assert "Unsupported" in (result.error or "")


def test_wrong_extension() -> None:
    result = validate_upload("test.txt", "application/pdf", 1024)
    assert result.valid is False
    assert ".pdf" in (result.error or "")


def test_filename_too_long() -> None:
    result = validate_upload("a" * 300 + ".pdf", "application/pdf", 1024)
    assert result.valid is False
    assert "too long" in (result.error or "")


def test_none_content_type_allowed() -> None:
    result = validate_upload("test.pdf", None, 1024)
    assert result.valid is True


def test_sanitize_removes_special_chars() -> None:
    # Parens are replaced with underscores
    assert sanitize_filename("my file (1).pdf") == "my file _1_.pdf"


def test_sanitize_truncates_long_names() -> None:
    name = "a" * 300 + ".pdf"
    sanitized = sanitize_filename(name)
    assert len(sanitized) <= 255
