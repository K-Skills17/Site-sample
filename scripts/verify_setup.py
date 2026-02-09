"""Verify environment setup - checks all dependencies and connections."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def check(label: str, fn) -> bool:
    try:
        fn()
        print(f"  \u2713 {label}")
        return True
    except Exception as e:
        print(f"  \u2717 {label}: {e}")
        return False


def main() -> None:
    print("LK Site Factory - Setup Verification\n")
    results = []

    # 1. Python version
    results.append(check(
        f"Python {sys.version.split()[0]} (need 3.11+)",
        lambda: None if sys.version_info >= (3, 11) else (_ for _ in ()).throw(
            RuntimeError("Python 3.11+ required")
        ),
    ))

    # 2. Dependencies
    print("\nDependencies:")
    for pkg in ["pydantic", "pydantic_settings", "supabase", "httpx", "anthropic", "bs4", "lxml", "tenacity", "phonenumbers", "loguru"]:
        results.append(check(f"  {pkg}", lambda p=pkg: __import__(p)))

    # 3. Environment variables
    print("\nEnvironment:")
    try:
        from app.config import get_settings
        settings = get_settings()
        results.append(check("SUPABASE_URL loaded", lambda: None if settings.supabase_url else (_ for _ in ()).throw(RuntimeError("Missing"))))
        results.append(check("SUPABASE_KEY loaded", lambda: None if settings.supabase_key else (_ for _ in ()).throw(RuntimeError("Missing"))))
        results.append(check("ANTHROPIC_API_KEY loaded", lambda: None if settings.anthropic_api_key else (_ for _ in ()).throw(RuntimeError("Missing"))))
    except Exception as e:
        print(f"  \u2717 Configuration: {e}")
        results.append(False)

    # 4. Supabase connection
    print("\nConnections:")
    try:
        from app.database import get_supabase_client
        db = get_supabase_client()
        results.append(check(
            "Supabase connection",
            lambda: db.table("businesses").select("id").limit(1).execute(),
        ))
    except Exception as e:
        print(f"  \u2717 Supabase: {e}")
        results.append(False)

    # 5. Directories
    print("\nDirectories:")
    for d in ["logs", "data"]:
        p = Path(d)
        results.append(check(f"{d}/ exists", lambda path=p: None if path.exists() else path.mkdir(parents=True)))

    # Summary
    passed = sum(1 for r in results if r)
    total = len(results)
    print(f"\n{'=' * 40}")
    print(f"Result: {passed}/{total} checks passed")
    if passed == total:
        print("All checks passed! Ready to go.")
    else:
        print("Some checks failed. Fix the issues above before proceeding.")
    print(f"{'=' * 40}")


if __name__ == "__main__":
    main()
