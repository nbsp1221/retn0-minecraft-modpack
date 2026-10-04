# 인간 제작 사례에 근거한 퀘스트 작성 가이드

작성: 2026-10-04. 목적은 이미 조사한 사례를 재사용하고, 레퍼런스를 다시 읽는 대신 그럴듯한 규칙을 발명하는 일을 막는 것이다.
이 문서는 관찰과 작업 지침을 담은 참고 자료다. 제품 권한은 [제품 계약](product-contract.md)에 있으며, 실제 설치 메커니즘은 [우리 팩 구현 지도](campaign-implementation.md)와 연결된 정확한 팩 데이터로 확인한다.
배치의 계량 진단은 [UI/UX 측정 설계](quest-ui-metrics-design.md)를 함께 참고한다.

## 먼저 기억할 것

좋은 제작 사례에서는 큰 목표, 생산 작업, 조작 안내, 선택지 비교, 성취 표시가 서로 다른 역할을 맡는다.
그 차이를 노드의 선정·크기·위치·연결·설명량·과제 방식에 반영한다. 이 역할 목록을 모든 장에 강제로 채우는 템플릿으로 쓰지는 않는다.
짧은 설명, 많은 보상, 적은 교차, 많은 노드, 병렬 배치 중 어느 하나도 좋은 퀘스트의 충분조건이 아니다.
설비와 실제 작업의 관계를 먼저 설계하고, 화면 장식은 해결할 문제가 확인됐을 때 선택한다.

## 조사한 실제 사례와 적용 한계

아래 식별자는 조사 시점의 고정 소스다. 저장소 HEAD가 출시 버전 또는 평판이 형성된 옛 버전과 같다고 가정하지 않는다.
외부 팩의 퀘스트 원문·좌표·과제·보상을 읽었으며, 그 팩을 완주하거나 모든 화면·레시피를 실행 검증한 것은 아니다.
인기도는 후보를 찾는 단서다. [추천 사례](https://www.reddit.com/r/feedthebeast/comments/17eg5c7/what_are_the_best_questing_modpacks/)와 [E2E에 대한 상반된 평가](https://www.reddit.com/r/feedthebeast/comments/gy0i0w/)처럼 팩의 평판과 개별 퀘스트 품질은 다를 수 있다.

| 사례·고정 소스 | 직접 관찰 | 적용할 때의 판단 |
| --- | --- | --- |
| [CABIN Stage 1](https://github.com/ThePansmith/CABIN/blob/10bf2d88cc072851ebe45acaf5a56c879a601bb8/config/ftbquests/quests/chapters/stage_1.snbt), [영문](https://github.com/ThePansmith/CABIN/blob/10bf2d88cc072851ebe45acaf5a56c879a601bb8/kubejs/assets/ftbquests/lang/en_us.json) | 원목·돌·모래·켈프 공급이 가공과 합류로 이어진다. 시작 `5799D55BB26BA52C`와 완료는 크게, 보조 정보는 작게 둔다. 톱 `5A055D0421861318`은 낮은 소모 때문에 자동 공급까지 필요 없다고 설명한다. | 공정 관계를 배치로 보여 주고 불필요한 자동화를 생략한다. 가상 메커니즘·수량·보상은 복사하지 않는다. CA&B와 CABIN을 독립 표본 두 개로 세지 않는다. |
| [Nomifactory](https://github.com/Nomifactory/Nomifactory/blob/5663dac9505f342d1dcd994f4eaa6ed73121b306/overrides/config/betterquesting/DefaultQuests.json) | 고로 `60`은 목적·구조·완성 피드백·전력 문제를 설명한다. 같은 퀘스트가 상세 장과 Progression에 재등장한다. 조립 라인 `286`은 48×48, 인접 자동화 안내 `804`는 24×24다. | 큰 설비와 새 조작법을 구분하고 가까이 둔다. 같은 목표의 다른 탐색 뷰는 중복 작업과 다르다. 긴 설명과 체크박스도 유효한 수단이다. |
| [GTNH 강철](https://github.com/GTNewHorizons/GT-New-Horizons-Modpack/blob/76e9d6c22ffdb317324a3baf562c05796663ad39/config/betterquesting/DefaultQuests/Quests/Tier05Steam-AAAAAAAAAAAAAAAAAAAAAg==/Blastoff-AAAAAAAAAAAAAAAAAAAAQQ==.json), [발전 선택](https://github.com/GTNewHorizons/GT-New-Horizons-Modpack/blob/76e9d6c22ffdb317324a3baf562c05796663ad39/config/betterquesting/DefaultQuests/Quests/Tier1LV-AAAAAAAAAAAAAAAAAAAAAw==/ChoicesChoices-AAAAAAAAAAAAAAAAAAAIXw==.json) | 강철 `65`는 Multiblock Goals를 안내하고 강철 8개를 확인한다. 발전 선택 `2143`은 여러 방식의 이점·불편·교체 시점을 설명한다. | 진행과 전문 설명을 연결한다. 비교 설명을 모든 발전기를 만들라는 요구로 바꾸지 않는다. GTNH의 난도·경제·긴 분량을 그대로 이식하지 않는다. |
| [StaTech Steam Age](https://github.com/TheStaticVoid/StaTech-Industry/blob/45057014b17f0bf884511f842e7dfdd051c94c4a/config/ftbquests/quests/chapters/2__steam_age.snbt) | 큰 보일러 `587FF748139BA962` 옆의 조작 안내 `0B22FBBA7374A2E5`가 슬롯 잠금·출력면·자동 배출을 설명한다. | 새 조작은 처음 필요한 곳에서 충분히 가르친다. 장의 범위가 넓으므로 123개라는 노드 수를 우리 장의 목표로 삼지 않는다. 조사본은 2.0.0-rc5 계열이며 옛 버전 평판과 구별한다. |
| [Monifactory The Factory](https://github.com/Omicron-Industries/Monifactory/blob/d8065c654def96451b7995f4bdb9e2d0134f3829/config/ftbquests/quests/chapters/the_factory.snbt), [Groundwork](https://github.com/Omicron-Industries/Monifactory/blob/d8065c654def96451b7995f4bdb9e2d0134f3829/config/ftbquests/quests/chapters/groundwork.snbt) | Wiremill `62BBD1F6767A4D90` 옆에 설정 회로 안내 `0381DCD3FD3C9ED2`가 있다. 부산물 처리 `61AD3760E271B431`는 이전에는 미뤄도 됐지만 이제 필요한 이유를 설명한다. | 설명의 시점을 실제 수요에 맞춘다. Nomifactory의 파생 계보로 표시하며 완전히 독립된 성공 표본으로 과대 집계하지 않는다. |
| [E2E](https://github.com/EnigmaticaModpacks/Enigmatica2Expert/blob/6d7a8769c6c6a8f9bfb468513439711327019c19/config/betterquesting/DefaultQuests.json) | Gates는 전체 해금 관계, 개별 모드 장은 세부 진행을 보여 준다. 일부 중간재 설명은 매우 짧고 보상 상자가 반복된다. | 전체 지도와 상세 작업의 분리는 유용하다. 유명 팩이라는 이유로 반복 설명·보상까지 이상적인 사례로 삼지 않는다. |

## 작성·검토할 때의 순서

1. **우리 게임의 실제 경로부터 확인한다.** 제품 계약·구현 지도·열린 문제를 읽고 시작 자원·공구·연료/전력·조작·출구·다음 고객이 연결되는지 확인한다. 작성 의도나 레퍼런스를 실제 작동의 증거로 쓰지 않는다. 그다음 플레이어의 일을 적는다. 지금 가진 능력, 만들 프로젝트, 새로 배우는 조작, 선택 가능한 방법, 완료 후 할 수 있는 일을 실제 메커니즘에 연결한다.
2. **역할이 맞는 사례를 고른다.** 자동화 합류는 CABIN, 기계 조작 안내는 StaTech/Nomifactory, 탐험 경로는 보호된 Twilight처럼 같은 문제를 푸는 구간을 나란히 본다.
3. **독립된 행동을 고른다.** 별도 공급·새 조작·운송·환류·실패 조건·투자 선택은 독립 노드 후보다. 단순 중간재는 생략할 수도 있고, 공정 변화를 보여 주기 위해 남길 수도 있다.
4. **정보를 배분한다.** 지도에서 목표와 소속을 읽고, 제목에서 대상을 찾고, 상세에서 행동과 실패 원인을 알아보게 한다. 서로 독립된 목표와 조작을 한 패널에 몰아넣거나 모든 내용을 상시 노출해 부담을 주는지 검토한다. 한 설비에 필요한 긴 설명은 같은 패널에 있을 수 있다.
5. **작업 관계를 배치한다.** 주 흐름, 지원 과제, 도움말과 성취 지점을 구별한다. 의도적인 직선·격자·위성 군집을 존중한다. 관계가 다른 장들을 동일한 도식으로 평준화하지 않는다.
6. **문구와 과제를 맞춘다.** 아이템 소유·업적·자기 보고 중 실제 검출 가능한 완료 상태를 명확히 한다. 기술명을 찾기 쉬운 제목과 유머를 섞고, 한국어·영어의 행동·주의사항을 일치시킨다.
7. **수치와 독립 비평으로 반례를 찾는다.** [측정 설계](quest-ui-metrics-design.md)의 지표는 조사 위치를 좁힌다. 검토자는 실제 후보·동일 역할 사례·정확한 메커니즘·보호 기준선을 보고, 작성자의 해설을 듣기 전에 판단한다.
8. **바뀐 경험을 확인한다.** 다음 목표 찾기, 선행 작업 추적, 조작 도움말 다시 찾기 같은 구체적인 행동을 본다. 소스 무결성·화면 구현·실제 이해·재미는 별개의 증거다.

## 복제하면 안 되는 일반화

- 모든 제목을 은유나 농담으로 만들지 않는다. 다시 찾아볼 때 기술명·아이템명으로 알아볼 수 있는지 본다.
- 모든 설명을 짧게 만들지 않는다. 복잡한 조작에는 충분한 안내가 필요하고 반복 공정에는 짧은 연결 문장이 적합할 수 있다.
- 모든 아이템을 노드로 만들거나, 모든 중간재를 없애지 않는다. 실제로 달라지는 행동이 판단 근거다.
- 모든 노드에 보상을 주지 않는다. 선택·성취·편의라는 용도와 우리 보상 정책을 먼저 본다.
- 체크박스라는 이유만으로 제거하지 않는다. 반대로 자기 보고를 반복시키는 과제가 독립된 의미를 갖는지는 검토한다.
- 선이 적거나 장이 비어 있다는 이유만으로 부족하다고 단정하지 않는다. 내용이 설명 속으로 과도하게 압축됐는지, 필요한 목표가 빠졌는지 조사한다.
- 선을 숨겨 교차 수만 줄이지 않는다. 플레이어가 선행관계를 찾는 부담도 함께 본다.
- 고정 캡션·장식·이미지는 문제를 해결하는 후보일 뿐 레퍼런스 준수의 증명이 아니다.

## 우리 팩의 교정 사례

Twilight Forest와 Bounty Hunter는 보호 기준선이다. [Twilight](../stacks/1.21.1/pack/sources/ftbquests/chapters/twilight_expedition.yaml)의 보스 주 경로와 국소 장비·수집 군집, [Bounty](../stacks/1.21.1/pack/sources/ftbquests/chapters/bounty_hunter.yaml)의 반복 행·열은 각각 내용에 맞는 구성이다.
Twilight의 원본 기준은 `c8c626a^`이며 원본 SNBT SHA-256은 `10fe7892bb7b0c5cddd0b1f2fae6c6e0cabdfcef346a3aeb54db635d5f3c71ff`다.
선형·반복이라는 추상적 이유로 고치지 않는다. 기준선의 한 수치를 모든 산업 장의 정답으로 복사하지도 않는다.

## 재발 방지를 위한 실제 실패 사례

- Create의 `광석 → 철 출하`, `켈프·점토 → 합금 보급` 고정 캡션은 CABIN에서 가져온 사례가 아니라 작성자의 가설이었다. 겹치지 않는다는 검사로 필요성을 승인한 것은 잘못이었다. 현재 캡션은 제거돼 있다.
- 첫 조작을 보완하면서 영문 설명 중앙값이 28.5→68.5단어로 증가했다. CABIN Stage 1의 20단어, StaTech Steam의 39단어는 조사 신호이지 상한이 아니다. 정보 배분·중복 제거 후 43.5단어가 됐지만 이해도 실증은 아니다. 긴 도움말 하나를 일반 목표 전체의 분량 근거로 사용하지 않는다.
- 01장의 13→8개 축소에서는 개별 지표만 보고 비교 경고를 승인에 연결하지 않았다. 실제 공급 작업이 설명에 묻혔고 첫 연료 경로가 미확인이었다. 이제 기존 Workbench `comparison_report`까지 실행하고 경고→원인→처분→남은 불확실성을 보고한다. 자세한 열린 판정은 [현재 기록](staged-remediation.md)에만 둔다.
- 단계별 부품 레시피·서버 로딩·좋은 화면이 있어도 새 플레이어의 처음부터 끝까지 진행은 입증되지 않는다. 게임 이해를 먼저 확보하고, 인간 제작 사례·LLM 독립 비평·수치 탐지를 모두 적용한다.

## 재사용할 추가 역할 사례

| 실제 레퍼런스 | 우리 문제와의 대응 / 복사 금지 |
| --- | --- |
| CABIN `10bf2d88`, 켈프 `608BF7BE3CB666F3`, 점토 세척 `729FB5DD07C234E8`, 합금 `73FCA432DEFC1DED`, Stage 1 완료 `3F45DFEF31838A00` | 독립 공급·합류·운전 성취. 모든 공급을 필수 자동화하거나 가상 메커니즘을 복사하지 않는다. |
| CABIN 같은 판, 실리콘 인쇄 `71D90A1E5D53FC0A`, 원료 탐색 `4761DAE59CDD93AF`, 출발 `47965C310D9847DC` | 단계별 작업과 최초 공급 탐색. Deployers 인쇄·다른 우주 모드의 원유/비행 조작을 우리 AE2/Stellaris에 이식하지 않는다. |
| StaTech `45057014`, First Ores `35CA2712BC60C09E`, First Hammer `7A29CB04322D488B`, 판재 `4679B4825F85EBB5` | 첫 가공이 설비 건설을 가능하게 하는 학습. 망치·판·관을 무조건 각각 노드로 만드는 근거가 아니다. |
| StaTech 같은 판, 폴리에틸렌 `537B78BA50218123`, 원자로 `0C73D9DE1468EBB1`, 상세 이론 `199D83C566FAF3F5` | 후속 수요와 운전/참고의 분리. MI 원자로 안전성을 Mekanism에 적용하지 않는다. |
| Monifactory `d8065c65`, 인쇄기 `295E3D32083676E6`, ME 안내 `0EF85170074E70B3`, 반환 `6E27B9938B280291`; Nomifactory `5663dac9`, `104`·`140`·`0` | 패턴·비소모 공구·반환·충전의 실제 학습. 다른 채널 설정과 구버전 자동 출력 제약은 복사하지 않는다. |

## 기록 재사용과 갱신

새 작업은 이 가이드의 역할 대응 사례를 재사용하고 새 문제·버전·메커니즘으로 근거가 부족할 때만 조사한다. 관찰 사실, 우리 공정과의 대응, 변형, 남은 가설을 기존 [현재 기록](staged-remediation.md)에 짧게 반영한다. 스크린샷·원본 코퍼스·장별 지표는 ignored 캐시에 두고 새 일지 문서를 만들지 않는다. 원본·후보·정확한 메커니즘·보호/거부 사례를 받은 독립 검토자는 작성자의 정당화보다 먼저 판단한다. 독립 비평도 실제 플레이어의 이해·선호·재미를 대신하지 않는다.
