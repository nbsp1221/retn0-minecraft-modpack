# Minecraft 1.16.5 legacy pack

이 디렉터리는 2026-08-23에 보존한 CurseForge 내보내기 `modpack.zip`을 독립적인 packwiz 팩으로 복구한 결과다.
원본 ZIP의 SHA-256은 `d82c89e9fd6c4607f71419179d101540a6b7caee573b49de1868ba25264e74dc`이며, manifest는 Minecraft 1.16.5, Forge 36.2.34와 91개 CurseForge 파일을 지정한다.

## 복구 범위

- 원본 manifest의 91개 다운로드 항목 중 89개를 같은 프로젝트·파일 ID로 보존했다.
- Corail Tombstone 6.9.7은 원본 CurseForge 파일과 SHA-1이 같은 Modrinth 파일로 배포 출처만 교체했다.
- 원본 override의 NaraeChat 0.7.1 JAR는 GitHub 릴리스 URL과 SHA-256으로 고정한 클라이언트 전용 packwiz 항목으로 전환했다.
- Smooth Font 리소스 팩은 저자가 CurseForge의 제3자 다운로드를 차단했고 동일 파일의 공식 대체 출처를 확인하지 못해 제외했다. 배포 제한을 우회하거나 JAR를 Git에 넣지 않는다.
- 원본의 `config/immersiveengineering-server.toml` 설정값은 보존하고 파일 끝 공백만 정규화했다.

월드, 플레이어 데이터, 서버 설정, 사용자별 옵션과 키 설정은 원본 CurseForge 내보내기에 없었으므로 복구 대상이 아니다.

## 확인된 한계

원본 Immersive Engineering 파일에는 기본값과 다른 값이 있지만, Forge 1.16.5의 월드별 서버 설정 위치는 `world/serverconfig/`이고 새 월드 기본값은 `defaultconfigs/`에서 공급한다. 현재 `config/`에 있는 원본 파일은 새 전용 서버의 실제 월드 설정에 적용되지 않았다. `defaultconfigs/`로 이동하면 밸런스가 달라질 수 있으므로 사용자 결정 전에는 이동하지 않는다.

깨끗한 Java 8 전용 서버는 70개 서버 측 아티팩트를 내려받아 healthy 상태가 되었고 `Done` 및 RCON `list` 확인을 통과했다. 다만 다음 네 개의 기존 데이터 정의는 로딩에 실패한다.

- Twilight Forest의 Tinkers' Construct 호환 advancement가 없는 `tconstruct:book`을 참조한다.
- Thermal의 Applied Energistics 2 호환 recipe가 없는 `thermal:ender_pearl_dust` 태그를 참조한다.
- Traffic Control + Roads의 guardrail recipe가 없는 `pole_for_sign` 아이템을 참조한다.
- Supplementaries의 Farmer's Delight 호환 block tag가 없는 `planter_rich` 블록을 참조한다.

서버 기동을 막지는 않지만 해당 호환 advancement, recipe 또는 tag는 사용할 수 없다. 정확한 복구를 우선해 모드 업데이트, 삭제, JAR 패치나 신규 데이터 로더 추가로 자동 수정하지 않았다. 엄격 로그 감사는 Forge 1.16.5가 최초 실행에서 생성하는 수천 개의 설정 기본값 보정 경고도 아직 허용 목록에 넣지 않으므로 실패한다. 포괄적인 예외로 실제 오류까지 숨기지 않는다.

현재 지식 레지스트리에는 이 레거시 팩의 플랫폼 프로젝트 90개 중 38개가 아직 등록되지 않았다. 따라서 `validate-mod-knowledge.py`는 실패하며, 각 프로젝트를 공식 출처로 조사하기 전까지 이 팩을 완전히 검토된 신규 릴리스로 간주하면 안 된다.

그래픽 클라이언트의 실제 시작, 멀티플레이 접속, 월드 생성과 기존 월드 호환성은 자동 검증 범위 밖이다. 특히 21개 클라이언트 전용 항목과 NaraeChat 입력 동작은 Java 8 클라이언트에서 직접 확인해야 한다.

## 검증

```bash
(cd packs/1.16.5 && packwiz refresh && packwiz list)
(cd packs/1.16.5 && packwiz modrinth export -o /tmp/retn0-1.16.5.mrpack)
python scripts/validate-pack.py packs/1.16.5
python scripts/validate-content.py packs/1.16.5
python scripts/validate-export.py packs/1.16.5 /tmp/retn0-1.16.5.mrpack
python scripts/validate-mod-knowledge.py packs/1.16.5
python scripts/server-smoke-test.py --pack packs/1.16.5 --fresh-volume --destroy-fresh-volume
```

마지막 두 명령은 위에 기록한 지식 레지스트리 공백, 레거시 데이터 오류와 아직 분류하지 않은 최초 실행 경고가 해결되기 전까지 의도적으로 실패한다. 실패를 예외 처리해 숨기지 않는다.
