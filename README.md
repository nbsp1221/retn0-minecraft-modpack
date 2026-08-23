# Modpack repository

2~4인 권장 산업 진행 모드팩이다. Create에서 시작해 Immersive Engineering, Mekanism, 원자력과 우주 개발로 이어지는 고정 레시피 진행과 한국어 우선 FTB Quests를 제공한다.

각 Minecraft 호환 라인은 `packs/<minecraft-version>/` 아래의 독립적인 packwiz 팩으로 관리한다. 버전, mod loader와 팩 메타데이터의 진실은 각 디렉터리의 `pack.toml`에 있다. 구조와 재현성의 경계는 [팩 재현성 정책](docs/pack-reproducibility.md)을 먼저 읽는다.

## 설치

Prism Launcher에서 릴리스로 배포된 `.mrpack`을 가져온다. 클라이언트와 서버는 같은 팩 버전을 사용해야 하며, 필요한 Java와 loader 버전은 선택한 packwiz root의 메타데이터를 따른다.

개발 체크아웃에서는 먼저 `packwiz`를 설치한 뒤 다음 명령으로 내보낸다.

```bash
PACK_ROOT=/absolute/path/to/selected/pack
(cd "$PACK_ROOT" && packwiz refresh)
(cd "$PACK_ROOT" && packwiz modrinth export -o /tmp/modpack.mrpack)
python scripts/validate-export.py "$PACK_ROOT" /tmp/modpack.mrpack
```

다운로드 아티팩트의 진실은 해당 팩의 `mods/*.pw.toml`이며 `index.toml`은 직접 수정하지 않는다.

## 전용 서버

`compose.yaml`은 개발 중 검증과 초대한 플레이어의 실제 플레이에 공통으로 사용하는 소규모 전용 서버를 정의한다.

```bash
docker compose up -d
python scripts/server-smoke-test.py --pack "$PACK_ROOT"
```

Minecraft Java 기본 TCP 포트 `25565`는 호스트의 모든 인터페이스에 바인딩된다.
서버의 이름, 주소, 게임 규칙과 접근 정책은 각 실제 설정 파일에만 정의한다.
RCON과 내부 packwiz 배포 서버는 호스트 포트로 게시하지 않는다.
공유기 포트포워딩, DNS, 백업 보존과 호스트 방화벽은 이 Compose 밖의 호스트·네트워크 계층에서 구성한다.

## 검증

```bash
uv sync --frozen
uv run python tests/ftb-quests/test_quest_tool.py
(cd "$PACK_ROOT" && packwiz refresh && packwiz list)
python scripts/validate-pack.py "$PACK_ROOT"
python scripts/validate-content.py "$PACK_ROOT"
python scripts/validate-mod-knowledge.py "$PACK_ROOT"
pnpm lint
docker compose config --quiet
git diff --check
python scripts/server-smoke-test.py --pack "$PACK_ROOT" --fresh-volume --destroy-fresh-volume
```

`server-smoke-test.py`는 지정한 팩과 현재 서버·월드를 검사한다. Compose가 선택하지 않은 팩은 `--fresh-volume`으로 격리된 서버에서만 검사한다. 팩 변경 후 완전한 최초 설치를 확인하려면 `--fresh-volume`으로 격리된 일회성 서버를 사용한다.
이미 healthy인 서버에서 장시간 월드 생성 부하와 재시작 검사는 `python scripts/server-soak-test.py`로 수행하며 기본 실행 시간은 30분이다.
soak test는 기존 Chunky 작업을 교체하고 마지막에 서버를 재시작하므로 실제 플레이 월드에서는 실행하지 않는다.
실제 플레이로 확인해야 하는 항목은 [플레이테스트 체크리스트](docs/playtest-checklist.md)에 분리되어 있다.
