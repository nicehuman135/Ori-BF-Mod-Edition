# Mod Edition: first reproducible build milestone

This is an experimental downstream project based on Deez-coder's Ori BF Port.
The upstream game, original Android application, and main branch are not modified.
The goal is to preserve the genuine game and later support separate fan campaigns.
No game files, converted game bundles, saves, license files, signing keys or proprietary
Unity DLLs should be committed to this public fork.

## 1. Prepare private Unity workspaces

Requirements: Unity **2022.3.62f3** with Android Build Support (SDK/NDK/OpenJDK),
Git, Python 3.9+, and a licensed editor. The original build scripts also require
the .NET 8 SDK and a Windows/Git Bash environment. Do not spend cloud build
minutes until all inputs are available.

Create two fresh empty Unity projects **outside this checkout** using Unity Hub.
Close the editor before staging. From the repository root, for example:

```powershell
python modding/prepare_project.py template C:/OriWork/Template
python modding/prepare_project.py runtime C:/OriWork/Runtime
```

The staging script copies the publicly available template code and runtime source
and pins HybridCLR 9.1.0 in the runtime package manifest. It refuses to overwrite
existing staged paths or write a project into the repository. The projects are
not complete or validated Unity builds; the script does not invoke Unity.

## 2. Recover the remaining inputs (not yet automated)

- Open the template workspace with the matching Unity editor; run the original
  `BuildTemplate.Run` editor method (see converter/TemplateProject).
  Android template outputs require subsequent converter-specific preparation;
  do not assume that merely copying the two raw bundles is sufficient.
- Assemble the converter kit: classdata.tpk, template, templatescene,
  compat-layouts/, levels.txt, shared.txt. Determine the exact generation of
  levels/shared lists and final template layout from converter sources and
  locally owned game data. See converter/README.md, "The whole game at once".
- Build the converter from converter/Spike; patch the six game DLLs from the
  developer's own Steam copy using the existing converter and appropriate
  Unity 2022 reference assemblies. These stay on the developer's machine.
- Generate OriPort.Glue.dll and Android ARM64 converter using the upstream
  build-glue.sh and Phone/build.sh (local path assumptions need correction).
- Sync global settings and the default physics material from the local
  extracted project using sync-game-settings.sh; install HybridCLR via
  HclrBuild.Install. Stage the kit and native executable following
  sync-game-test.sh. Do not put original game DLLs into StreamingAssets.
- Before a runtime APK build, audit any hardcoded app-ID references, change
  the test app to a separate ID and use our own signing key. Keep the official
  port installed independently. Then use HclrBuild.BuildGameTest with the
  local patched DLL directory, and verify import and ordinary gameplay.

## Acceptance criteria

1. A clean private workspace can be created without the author's private scripts.
2. Kit generation and APK assembly succeed with documented local inputs.
3. The independently installed APK imports a legally owned game copy and loads
   the original title, save selection and real gameplay without missing scripts.
4. Only then add a separate campaign loader, isolated saves and a first custom
   scene bundle. A loaded Unity scene alone is not proof of working Ori gameplay.

Status: source staging implemented; Unity compilation, kit generation and device
testing have not been performed. No APK is provided.
