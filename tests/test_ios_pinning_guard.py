"""Tests for iOS SPKI pinning release gates and build configuration wiring."""
import base64
import os
import pathlib
import plistlib
import re
import shutil
import subprocess

import pytest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
VALIDATE_SCRIPT = REPO_ROOT / "scripts" / "validate_spki_pins.sh"
IOS_BUILD_SCRIPT = REPO_ROOT / "scripts" / "build_signed_ios_ipa.sh"
CODEMAGIC_YAML = REPO_ROOT / "codemagic.yaml"
GITHUB_IOS_WORKFLOW = REPO_ROOT / ".github" / "workflows" / "build_ios.yml"
INFO_PLIST = REPO_ROOT / "mobile" / "ios" / "Runner" / "Info.plist"
PBXPROJ = REPO_ROOT / "mobile" / "ios" / "Runner.xcodeproj" / "project.pbxproj"

PIN_1 = "sha256/47DEQpj8HBSa+/TImW+5JCeuQeRkm5NMpJWZG3hSuFU="
PIN_2 = "sha256//kR7v8lH8s3bX9K6p2q5w8y0z1a2b3c4d5e6f7g8h9i0="


def _find_git_bash() -> str | None:
    for candidate in (r"C:\Program Files\Git\bin\bash.exe", shutil.which("bash")):
        if candidate and os.path.exists(candidate):
            return candidate
    return None


def _run_bash(script: pathlib.Path, args: list[str], extra_env: dict[str, str]) -> subprocess.CompletedProcess:
    bash = _find_git_bash()
    assert bash is not None
    env = os.environ.copy()
    env.pop("GOON_SPKI_PINS", None)
    env.pop("GOON_ENV", None)
    env.pop("DART_DEFINES", None)
    env.pop("CONFIGURATION", None)
    env.update(extra_env)
    return subprocess.run(
        [bash, script.as_posix(), *args],
        cwd=str(REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )


def _encode_dart_defines(*items: str) -> str:
    return ",".join(base64.b64encode(item.encode("utf-8")).decode("ascii") for item in items)


@pytest.mark.skipif(_find_git_bash() is None, reason="bash not available")
def test_validate_spki_pins_direct_env_guards():
    res_missing = _run_bash(VALIDATE_SCRIPT, [], {})
    assert res_missing.returncode != 0
    assert "RELEASE BUILD BLOCKED" in res_missing.stderr

    res_placeholder = _run_bash(
        VALIDATE_SCRIPT,
        [],
        {"GOON_SPKI_PINS": f"sha256/PLACEHOLDER_PRIMARY_KEY,{PIN_2}"},
    )
    assert res_placeholder.returncode != 0
    assert "placeholder" in res_placeholder.stderr.lower()

    res_single = _run_bash(VALIDATE_SCRIPT, [], {"GOON_SPKI_PINS": PIN_1})
    assert res_single.returncode != 0
    assert "at least 2" in res_single.stderr

    res_dup = _run_bash(VALIDATE_SCRIPT, [], {"GOON_SPKI_PINS": f"{PIN_1},{PIN_1}"})
    assert res_dup.returncode != 0
    assert "at least 2 distinct" in res_dup.stderr

    res_valid = _run_bash(VALIDATE_SCRIPT, [], {"GOON_SPKI_PINS": f"{PIN_1},{PIN_2}"})
    assert res_valid.returncode == 0, res_valid.stderr
    assert "PASS: 2 distinct valid SPKI pin(s)" in res_valid.stdout

    res_dev = _run_bash(VALIDATE_SCRIPT, [], {"GOON_ENV": "development"})
    assert res_dev.returncode == 0
    assert "Skipping SPKI pin gate" in res_dev.stdout


@pytest.mark.skipif(_find_git_bash() is None, reason="bash not available")
def test_validate_spki_pins_xcode_dart_defines_mode():
    res_debug = _run_bash(
        VALIDATE_SCRIPT,
        ["--xcode"],
        {"CONFIGURATION": "Debug"},
    )
    assert res_debug.returncode == 0
    assert "Debug" in res_debug.stdout

    res_release_missing = _run_bash(
        VALIDATE_SCRIPT,
        ["--xcode"],
        {
            "CONFIGURATION": "Release",
            "DART_DEFINES": _encode_dart_defines("FLUTTER_WEB=false"),
        },
    )
    assert res_release_missing.returncode != 0
    assert "RELEASE BUILD BLOCKED" in res_release_missing.stderr

    res_release_valid = _run_bash(
        VALIDATE_SCRIPT,
        ["--xcode"],
        {
            "CONFIGURATION": "Release",
            "DART_DEFINES": _encode_dart_defines(
                "GOON_ENV=production",
                f"GOON_SPKI_PINS={PIN_1},{PIN_2}",
            ),
        },
    )
    assert res_release_valid.returncode == 0, res_release_valid.stderr
    assert "PASS: 2 distinct valid SPKI pin(s)" in res_release_valid.stdout


@pytest.mark.skipif(_find_git_bash() is None, reason="bash not available")
def test_build_signed_ios_ipa_fails_loudly_without_valid_pins():
    res = _run_bash(IOS_BUILD_SCRIPT, [], {"GOON_SPKI_PINS": "sha256/PLACEHOLDER_BAD"})
    assert res.returncode != 0
    assert "RELEASE BUILD BLOCKED" in res.stderr


def test_ios_ci_and_pbxproj_wire_spki_pin_gates():
    cm_text = CODEMAGIC_YAML.read_text(encoding="utf-8")
    assert "flutter-ios-workflow:" in cm_text
    assert "ios-native-workflow:" in cm_text
    flutter_section, native_section = cm_text.split("ios-native-workflow:", 1)
    for wf_name, wf_text in (
        ("flutter-ios-workflow", flutter_section),
        ("ios-native-workflow", native_section),
    ):
        assert "validate_spki_pins.sh" in wf_text, f"{wf_name} missing validate_spki_pins.sh"
        assert "check_pins_live.sh" in wf_text, f"{wf_name} missing check_pins_live.sh"
    assert '--dart-define="GOON_SPKI_PINS=' in flutter_section

    pbx = PBXPROJ.read_text(encoding="utf-8")
    assert "B1F4D2A12D00000100ABCDEF /* Validate SPKI Pins */" in pbx
    assert 'validate_spki_pins.sh\\" --xcode' in pbx
    assert pbx.count("{") == pbx.count("}")
    assert pbx.count("(") == pbx.count(")")
    assert pbx.startswith("// !$*UTF8*$!")
    assert "rootObject = 97C146E61CF9000F007C117D" in pbx

    # Structural check: every Runner buildPhase UUID has a matching definition and Validate precedes Run Script
    m_phases = re.search(
        r"97C146ED1CF9000F007C117D /\* Runner \*/ = \{.*?buildPhases = \((.*?)\);",
        pbx,
        re.S,
    )
    assert m_phases is not None
    phase_ids = re.findall(r"([A-F0-9]{24})\s+/\*", m_phases.group(1))
    assert "B1F4D2A12D00000100ABCDEF" in phase_ids
    assert "9740EEB61CF901F6004384FC" in phase_ids
    assert phase_ids.index("B1F4D2A12D00000100ABCDEF") < phase_ids.index("9740EEB61CF901F6004384FC")
    for pid in phase_ids:
        assert re.search(rf"^\s*{pid}\s+/\*.*?\*/\s*=\s*\{{", pbx, re.M), f"Missing pbxproj block for {pid}"


def test_ios_info_plist_strict_https_ats_and_valid_syntax():
    with INFO_PLIST.open("rb") as f:
        plist = plistlib.load(f)

    ats = plist.get("NSAppTransportSecurity")
    assert isinstance(ats, dict)
    assert ats.get("NSAllowsArbitraryLoads") is False
    assert "NSAllowsLocalNetworking" not in ats
    assert "NSExceptionDomains" not in ats
    assert "NSAllowsArbitraryLoadsInWebContent" not in ats


def test_github_actions_ios_workflow_wires_spki_pin_gates():
    wf = GITHUB_IOS_WORKFLOW.read_text(encoding="utf-8")
    assert "secrets.GOON_SPKI_PINS" in wf
    assert "validate_spki_pins.sh" in wf
    assert "check_pins_live.sh" in wf
    assert '--dart-define=GOON_ENV="${GOON_ENV:-production}"' in wf
    assert wf.count('--dart-define="GOON_SPKI_PINS=${GOON_SPKI_PINS:-}"') == 2
