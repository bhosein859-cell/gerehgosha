#!/usr/bin/env python3
"""Configure Android permissions and desugaring for the Flutter app."""

from pathlib import Path
import re
import sys


NL = chr(10)
APP_DIR = Path(__file__).resolve().parent.parent / "android" / "app"


def add_manifest_settings() -> None:
    manifest = APP_DIR / "src" / "main" / "AndroidManifest.xml"
    if not manifest.is_file():
        raise SystemExit(f"Android manifest not found: {manifest}")

    text = manifest.read_text(encoding="utf-8")
    application_index = text.find("<application")
    if application_index < 0:
        raise SystemExit(f"<application> element not found in {manifest}")

    before = text[:application_index]
    application = text[application_index:]
    application = re.sub(
        r'android:label="[^"]+"',
        'android:label="گره‌گشا"',
        application,
        count=1,
    )
    text = before + application

    for permission in (
        "android.permission.CAMERA",
        "android.permission.RECORD_AUDIO",
    ):
        declaration = f'<uses-permission android:name="{permission}"/>'
        if declaration in text:
            continue
        application_index = text.find("<application")
        line_start = text.rfind(NL, 0, application_index) + 1
        indent = text[line_start:application_index]
        text = text[:line_start] + indent + declaration + NL + text[line_start:]

    manifest.write_text(text, encoding="utf-8")
    print(f"Configured app label and permissions in {manifest}")


def insert_after_block_open(text: str, block_name: str, lines: list[str]) -> str:
    marker = f"{block_name} {{"
    marker_index = text.find(marker)
    if marker_index < 0:
        raise SystemExit(f"Gradle block not found: {marker}")

    line_start = text.rfind(NL, 0, marker_index) + 1
    indent = text[line_start:marker_index]
    marker_end = marker_index + len(marker)
    inserted = NL + NL.join(indent + "    " + line for line in lines)
    return text[:marker_end] + inserted + text[marker_end:]


def configure_gradle(path: Path, *, kotlin_dsl: bool) -> None:
    if not path.is_file():
        return

    text = path.read_text(encoding="utf-8")
    flag = (
        "isCoreLibraryDesugaringEnabled = true"
        if kotlin_dsl
        else "coreLibraryDesugaringEnabled true"
    )
    dependency = (
        'coreLibraryDesugaring("com.android.tools:desugar_jdk_libs:2.1.4")'
        if kotlin_dsl
        else "coreLibraryDesugaring 'com.android.tools:desugar_jdk_libs:2.1.4'"
    )

    if "isCoreLibraryDesugaringEnabled" not in text and "coreLibraryDesugaringEnabled" not in text:
        if "compileOptions {" not in text:
            text = insert_after_block_open(
                text,
                "android",
                ["compileOptions {", "    " + flag, "}"],
            )
        else:
            text = insert_after_block_open(text, "compileOptions", [flag])

    if "coreLibraryDesugaring(" not in text and "coreLibraryDesugaring '" not in text:
        if "dependencies {" in text:
            text = insert_after_block_open(text, "dependencies", [dependency])
        else:
            text += (
                NL
                + NL
                + "dependencies {"
                + NL
                + "    "
                + dependency
                + NL
                + "}"
                + NL
            )

    path.write_text(text, encoding="utf-8")
    print(f"Enabled core library desugaring in {path}")


def configure_android_subprojects(path: Path, *, kotlin_dsl: bool) -> None:
    if not path.is_file():
        return

    text = path.read_text(encoding="utf-8")
    marker = "// GerehGosha: align Android plugin compile SDK"
    if marker in text:
        return

    if kotlin_dsl:
        block = [
            marker,
            "subprojects {",
            "    afterEvaluate {",
            '        val androidExtension = project.extensions.findByName("android")',
            "        if (androidExtension != null) {",
            "            val sdkMethod = androidExtension.javaClass.methods.firstOrNull {",
            '                it.name == "setCompileSdk" && it.parameterCount == 1 && it.parameterTypes[0].name == "int"',
            "            } ?: androidExtension.javaClass.methods.firstOrNull {",
            '                it.name == "compileSdkVersion" && it.parameterCount == 1 && it.parameterTypes[0].name == "int"',
            "            }",
            "            if (sdkMethod == null) {",
            '                throw GradleException("Unable to set compileSdk 36 for ${project.name}")',
            "            }",
            "            sdkMethod.invoke(androidExtension, 36)",
            "        }",
            "    }",
            "}",
        ]
    else:
        block = [
            marker,
            "subprojects {",
            "    afterEvaluate { subproject ->",
            "        def androidExtension = subproject.extensions.findByName('android')",
            "        if (androidExtension != null) {",
            "            def sdkMethod = androidExtension.metaClass.getMetaMethod('compileSdkVersion', Integer.TYPE)",
            "            if (sdkMethod != null) {",
            "                sdkMethod.invoke(androidExtension, 36)",
            "            } else {",
            "                androidExtension.compileSdk = 36",
            "            }",
            "        }",
            "    }",
            "}",
        ]

    configured_block = NL.join(block)
    existing_subprojects = text.find("subprojects {")
    if existing_subprojects >= 0:
        insertion_point = text.rfind(NL, 0, existing_subprojects) + 1
        text = (
            text[:insertion_point]
            + configured_block
            + NL
            + NL
            + text[insertion_point:]
        )
    else:
        text += NL + NL + configured_block + NL
    path.write_text(text, encoding="utf-8")
    print(f"Aligned Android plugin compile SDK in {path}")


def main() -> None:
    add_manifest_settings()

    kotlin_gradle = APP_DIR / "build.gradle.kts"
    groovy_gradle = APP_DIR / "build.gradle"
    if kotlin_gradle.is_file():
        configure_gradle(kotlin_gradle, kotlin_dsl=True)
    elif groovy_gradle.is_file():
        configure_gradle(groovy_gradle, kotlin_dsl=False)
    else:
        sys.exit(f"Android app Gradle file not found under {APP_DIR}")

    android_dir = APP_DIR.parent
    kotlin_root_gradle = android_dir / "build.gradle.kts"
    groovy_root_gradle = android_dir / "build.gradle"
    if kotlin_root_gradle.is_file():
        configure_android_subprojects(kotlin_root_gradle, kotlin_dsl=True)
    elif groovy_root_gradle.is_file():
        configure_android_subprojects(groovy_root_gradle, kotlin_dsl=False)
    else:
        sys.exit(f"Android root Gradle file not found under {android_dir}")


if __name__ == "__main__":
    main()
