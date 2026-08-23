# retn0 Minecraft Modpack

Minecraft 1.21.1 NeoForge 기반의 2~4인 권장 산업 진행 모드팩이다.
Create에서 시작해 Immersive Engineering, Mekanism, 원자력과 우주 개발로 이어지는 고정 레시피 진행과 한국어 우선 FTB Quests를 제공한다.

## 설치

Prism Launcher에서 릴리스로 배포된 `.mrpack`을 가져온다.
Java 21과 메모리 8~12 GiB를 권장하며, 클라이언트와 서버는 같은 팩 버전을 사용해야 한다.

개발 체크아웃에서는 먼저 `packwiz`를 설치한 뒤 다음 명령으로 내보낸다.

```bash
packwiz refresh
packwiz modrinth export -o /tmp/retn0-industrial-progression.mrpack
python scripts/validate-export.py /tmp/retn0-industrial-progression.mrpack
```

팩 버전, Minecraft 버전과 NeoForge 버전의 진실은 `pack.toml`에 있다.
다운로드 아티팩트의 진실은 `mods/*.pw.toml`이며 `index.toml`은 직접 수정하지 않는다.

## 전용 서버

`compose.yaml`은 QA와 초대한 플레이어를 위한 소규모 전용 서버 설치 경로를 재현한다.

```bash
docker compose up -d
python scripts/qa-smoke.py
```

Minecraft Java 기본 TCP 포트 `25565`는 호스트의 모든 인터페이스에 바인딩된다.
서버는 온라인 계정 인증, 보안 프로필과 화이트리스트를 강제하므로 공개 전에 허용할 Java 프로필 이름을 등록해야 한다.
RCON과 내부 packwiz 배포 서버는 호스트 포트로 게시하지 않는다.
공유기 포트포워딩, DNS, 백업 보존과 호스트 방화벽은 운영 환경에서 별도로 구성한다.

## 검증

```bash
packwiz refresh
packwiz list
python scripts/validate-pack.py
python scripts/validate-content.py
python scripts/validate-mod-knowledge.py
git diff --check
python scripts/qa-smoke.py --fresh-volume --destroy-fresh-volume
```

`qa-smoke.py`는 기본적으로 현재 서버와 월드를 재사용하므로 팩 변경 후에는 서버를 재시작하거나 새 볼륨 검사를 사용한다.
이미 healthy인 서버에서 장시간 월드 생성 부하와 재시작 검사는 `python scripts/qa-soak.py`로 수행하며 기본 실행 시간은 30분이다.
이 검사는 기존 Chunky 작업을 교체하고 마지막에 서버를 재시작하므로 QA 전용 월드에서만 실행한다.
실제 플레이로 확인해야 하는 항목은 [플레이테스트 체크리스트](docs/playtest-checklist.md)에 분리되어 있다.
