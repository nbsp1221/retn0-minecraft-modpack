# 레퍼런스에서 도출한 산업·퀘스트 설계 목표

2026-10-04 비교. 우리 팩의 기준 상태는 `bebc8c7`이다. 승인된 제품 의도는 [제품 계약](product-contract.md), 현재 우선순위는 [플레이어 가치 목표](player-value-goals.md)를 따른다.
이 문서는 비교 근거와 개선 제안이며 새로운 진행 강제나 보상 정책의 승인이 아니다.

## 결론과 비교 범위

선택한 산업팩의 대표 구간에서 반복되는 설계는 **필요한 생산물을 제시하고 → 작은 공정을 배우고 → 공급망을 합치고 → 기존 노동을 줄이며 다음 생산 능력을 얻는 흐름**이다.
따라서 목표는 퀘스트 수나 기술 단계 수를 맞추는 것이 아니라 이 흐름이 우리 플레이어에게도 읽히고 실제로 작동하게 하는 것이다.
우리 팩은 이미 화학 분기·합류, 이전 주조 공장의 재사용, AE2 실제 주문 실습에 대응하는 설계를 갖고 있다.
이번 비교로 전면 재설계가 필요하다는 결론은 나오지 않았다. 구현된 이득을 설명하지 않는 구체적 누락과 일부 학습 의존성의 검토 후보가 나왔다.

| 레퍼런스와 고정 리비전 | 선택 이유와 조사 범위 |
| --- | --- |
| [CABIN `10bf2d8`](https://github.com/ThePansmith/CABIN/tree/10bf2d88cc072851ebe45acaf5a56c879a601bb8) | Create 공장 프로젝트와 공급망 합류. Stage 1 퀘스트·영문·해당 레시피를 대조했다. Above and Beyond의 리메이크 계열이므로 두 팩을 독립 표본으로 세지 않는다. |
| [StaTech Industry `4505701`](https://github.com/TheStaticVoid/StaTech-Industry/tree/45057014b17f0bf884511f842e7dfdd051c94c4a) | 수동 작업에서 산업 설비로 넘어가는 학습과 화학 공급망. 조사본은 **2.0.0-rc5**, 예전 1.x가 아니다. 시작·증기·PTFE 구간의 퀘스트와 일부 정확한 스크립트를 대조했다. |
| [Monifactory `d8065c6`](https://github.com/Omicron-Industries/Monifactory/tree/d8065c654def96451b7995f4bdb9e2d0134f3829) | 반복 부품 생산과 설비 개선의 동기. **Normal 모드**의 Genesis 및 공통 Progression/The Factory/Matter-Energy 일부를 비교했다. |
| [ATM10 `2aa4377`](https://github.com/AllTheMods/ATM-10/tree/2aa4377517a1c55b87790566e564ec08e3a8b96f) | 선택형 기능 안내와 정보량 조절의 보조 사례. Storage·ATM Star 퀘스트와 영·한 문구를 읽었으며 전체 레시피 연결은 조사하지 않았다. |

세 산업팩은 각각 독립된 서브에이전트가 현재 소스와 비교했고, ATM10은 주 에이전트가 조사했다. 인기나 다운로드 수를 품질의 증명으로 사용하지 않았다.
이는 목적이 맞는 사례의 제한된 소스 비교다. 전 캠페인 플레이, 현재 클라이언트 시각 평가, 재미·소요시간·협동 효율을 직접 측정한 결과는 아니다.
StaTech 로컬 사본의 기존 수정 설정은 비교 근거에서 제외했고, sparse checkout의 누락 파일은 해당 HEAD에서 읽었다.

## 사례에서 실제로 관찰한 설계

**CABIN: 지금 만드는 재료의 고객이 보인다.** 다시마와 모래·점토가 합류해 벽돌과 합금을 만들고, 목재 가공선과 함께 메커니즘·기계 생산에 이어진다. 메커니즘은 후속 기계 레시피의 반복 재료다. 반대로 소모가 적은 톱은 자동화하지 않아도 된다고 안내하고, 수동 부트스트랩도 허용한다. 참고 퀘스트는 합류 `72BE175C83834838`, 메커니즘 `675C395B2074C24C`, 톱 `5A055D0421861318`이다. [Stage 1](https://github.com/ThePansmith/CABIN/blob/10bf2d88cc072851ebe45acaf5a56c879a601bb8/config/ftbquests/quests/chapters/stage_1.snbt), [문구](https://github.com/ThePansmith/CABIN/blob/10bf2d88cc072851ebe45acaf5a56c879a601bb8/kubejs/assets/ftbquests/lang/en_us.json), [레시피](https://github.com/ThePansmith/CABIN/blob/10bf2d88cc072851ebe45acaf5a56c879a601bb8/kubejs/server_scripts/recipes/chapters.js).

**StaTech: 조작을 배우고 실제 문제에 다시 쓴다.** 첫 보일러 다음의 `0B22FBBA7374A2E5`는 출력 방향·슬롯 잠금·자동 배출을 설명하고 렌치를 준다. 뒤의 물 펌프는 이 조작으로 수동 급수를 대체한다. PTFE에서는 불화수소와 클로로포름의 독립 공급이 TFE로 합쳐지고, PTFE가 디지털 회로 부품의 재료로 이어진다. 정확한 화학 스크립트에서도 해당 합류와 부산물 염산이 확인된다. 중간 유체 과제는 선택형 버킷과 체크마크이므로 공장 운전을 자동 증명하지는 않는다. [Steam Age](https://github.com/TheStaticVoid/StaTech-Industry/blob/45057014b17f0bf884511f842e7dfdd051c94c4a/config/ftbquests/quests/chapters/2__steam_age.snbt), [Advanced Electronics](https://github.com/TheStaticVoid/StaTech-Industry/blob/45057014b17f0bf884511f842e7dfdd051c94c4a/config/ftbquests/quests/chapters/4__adv_electronics.snbt), [화학 레시피](https://github.com/TheStaticVoid/StaTech-Industry/blob/45057014b17f0bf884511f842e7dfdd051c94c4a/kubejs/server_scripts/mods/modern_industrialization/chemical_reactor.js).

**Monifactory: 이미 하는 일을 개선하는 설비를 선택한다.** 조합 트리 사용법을 먼저 가르친 뒤 첫 회로에서 묶음 제작에 다시 사용한다. 전력 통합 퀘스트 `2D31856F6EF1ED69`는 Wiremill과 Bender를 추천하지만 다른 기계를 먼저 고를 수 있다고 명시한다. Wiremill·Bender·Assembler도 서로 직렬로 묶지 않는다. 설비 문구가 기존 수작업 대비 이득을 설명하며, 레시피에서는 초반 회로 기판 재료가 뒤의 유체 투입 조립에도 쓰인다. 문구에 적힌 기본 모드의 수율 수치까지 이번에 JAR로 검증한 것은 아니다. [Normal Genesis](https://github.com/Omicron-Industries/Monifactory/blob/d8065c654def96451b7995f4bdb9e2d0134f3829/config-overrides/normal/ftbquests/quests/chapters/genesis.snbt), [The Factory](https://github.com/Omicron-Industries/Monifactory/blob/d8065c654def96451b7995f4bdb9e2d0134f3829/config/ftbquests/quests/chapters/the_factory.snbt), [회로 기판 레시피](https://github.com/Omicron-Industries/Monifactory/blob/d8065c654def96451b7995f4bdb9e2d0134f3829/kubejs/server_scripts/Early_Game.js).

**ATM10: 필요한 선택과 실패 원인에 설명을 배치한다.** Storage는 전력 없는 저장 선택지, 컨트롤러의 입출력 역할, 넘침 때문에 생산선이 막힐 때의 void upgrade를 설명한다. 비슷한 업그레이드를 모두 반복 설명하지 않고 기존 안내를 참조한다. 다만 한국어의 기술적 power를 ‘힘(power)’으로 옮긴 사례처럼 자연스러움을 그대로 모범으로 삼기 어려운 문구도 있다. [영문 Storage](https://github.com/AllTheMods/ATM-10/blob/2aa4377517a1c55b87790566e564ec08e3a8b96f/config/ftbquests/quests/lang/en_us/chapters/storage.snbt), [한국어 Storage](https://github.com/AllTheMods/ATM-10/blob/2aa4377517a1c55b87790566e564ec08e3a8b96f/config/ftbquests/quests/lang/ko_kr/chapters/storage.snbt).

## 공통 특징을 우리 목표로 바꾸면

아래 상태는 대표 구간의 소스 대응이며 전체 캠페인의 품질 점수는 아니다. 경험상의 효과는 설계 가설로 남긴다.

| 도출한 목표 | 비교 근거 | 우리 팩의 현재 대응과 남은 판단 |
| --- | --- | --- |
| 다음 생산물 때문에 지금 공장을 만들고 싶어진다 | CABIN 메커니즘, StaTech PTFE→회로, Monifactory 반복 회로·모터 | 강철 부품·프로세서→케이싱, HDPE→로켓 엔진은 실제 고객이 있다. 선택형 합금 과제의 ‘다음 기계’는 더 구체적인 안내 후보다. |
| 새 설비가 기존 손작업·자원 부담을 줄인다는 점이 읽힌다 | CABIN 선택적 자동화, StaTech 펌프, Monifactory 기계별 개선 설명 | 프레스·펌프는 이득을 설명한다. 안산암 합금 믹서의 원료 절감은 구현돼 있지만 마지막 합금 과제에 설명이 없다. |
| 배운 조작을 응용하고 마지막에 실제 공정을 통합한다 | StaTech 첫 기계 조작→펌프, Monifactory 계획→회로 제작 | AE2 상자→판재→프로세서→케이싱 주문 실습이 구체적이다. 일부 과제의 필수 설비 안내와 의존성 정합성은 검토 후보다. |
| 독립된 문제는 선택·분담하고 실제 재료가 만나는 곳에서 합친다 | CABIN 공급선, StaTech 화학, Monifactory 병렬 기계 | 고분자 화학의 분기·합류, 저장 방식 대안이 이미 있다. 모든 가지를 강제로 합치는 변경은 근거가 없다. |
| 앞 공장이 다음 시대에도 쓸모 있다 | CABIN 반복 메커니즘, StaTech 부산물 재사용, Monifactory 기판 재사용 | 선광 결과를 기존 주조로 돌려보내고 IE·AE2 부품을 후속 생산에 쓴다. 실제 플레이에서 얼마나 자연스럽게 재사용하는지는 미확인이다. |
| 막히는 지점에서 원인과 다음 행동을 알 수 있다 | CABIN 필터·병목, StaTech 출력 방향, ATM10 넘침 처리 | 가스 출구, 재고 제어, AE2 수동 반환 오인 방지 안내가 있다. 초보자의 발견 가능성과 화면 읽기는 별도 판단이 필요하다. |

현실 고증과 한국어 품질은 이 표본 전체의 공통 속성이라고 단정할 수 없다. CABIN의 가상 재료나 ATM10의 마법도 각 팩의 목적을 수행한다.
우리에게 적용할 현실 고증은 사용자가 강조한 초기 주조처럼 **원인과 결과를 납득시키고 유용한 선택을 만드는 수준**이다. 공정을 길게 늘리는 것 자체가 목표가 아니다.
한국어·영어 자연스러움, 퀘스트 분량·보상·성취감은 별도 사용자 요구로 유지하고 해당 구간을 실제로 읽으며 평가한다.
레퍼런스의 산업 재료·화폐·무작위 보상은 우리 보상 정책과 다르거나 구매력이 미조사되어 있으므로 그대로 복제하지 않는다.

## 지금 바꿀 가치가 있는 것과 보존할 것

1. **확인된 작은 누락:** [안산암 합금 레시피](../stacks/1.21.1/pack/kubejs/server_scripts/progression/andesite_alloy.js)는 수동으로 벽돌 2+안산암 2→합금 2, 믹서로 벽돌 1+안산암 1→합금 2다. [최종 합금 과제](../stacks/1.21.1/pack/sources/ftbquests/chapters/create_ore_beneficiation.yaml)의 `alloy_supply`는 수동 마무리를 허용하지만 이미 있는 믹서의 원료 절감을 설명하지 않는다. 이득을 알려 플레이어가 업그레이드를 선택하게 하는 것이 작은 첫 개선 후보다. 전체 비용·속도가 두 배 좋아진다는 뜻은 아니다.
2. **설계 검토 후보:** [디지털 화학](../stacks/1.21.1/pack/sources/ftbquests/chapters/digital_chemistry.yaml)의 `processor_workshop`이 특정 전력 예산 학습을 필수로 요구해야 하는지, [공장 네트워크](../stacks/1.21.1/pack/sources/ftbquests/chapters/factory_network.yaml)의 `processor_patterns`가 CPU·공급기 안내와 충분히 연결되는지 살핀다. 레시피 선행조건과 필수 학습 이유를 모두 본 뒤 결정하며 현재는 확정 결함이 아니다.
3. **보존할 강점:** 공장 네트워크의 실제 주문·반환 확인, [고분자 화학](../stacks/1.21.1/pack/sources/ftbquests/chapters/polymer_chemistry.yaml)의 서로 다른 공급과 출구 문제, 선광 결과의 주조 복귀를 유지한다. 표본의 단순 소유·체크마크 과제보다 구체적인 운영 목표다. 다만 체크마크는 여전히 자기 보고다.
4. **좁은 경험 확인:** 개선한 한 구간에서 ‘무엇을 왜 만들지 알았는가, 배운 조작을 다시 썼는가, 다음 설비를 스스로 원했는가’를 독립적으로 검토한다. 기계 시험은 해당 공급·주문이 실제 작동하는 데 한정하고, 화면 문제는 바뀐 구간을 본다. 이유 없이 전권 캡처·전체 서버 시험을 반복하지 않는다.

이번 작업은 비교와 목표 구체화까지다. 게임 콘텐츠·레시피 변경과 새 플레이 시험은 수행하지 않았다.

## 사용자가 제안한 함수 f와 진행 평가

`f(우리 팩, 대상 플레이어, 같은 역할의 레퍼런스 구간) → 플레이 가능성 + 설계 특성별 비교 + 판단 근거의 확실성`으로 해석한다.
플레이 불능은 높은 퀘스트 점수로 상쇄할 수 없는 조건이다. 그 위에서 목적·학습·통합·선택·이득·표현을 비교한다.
이 작은 표본으로 가중치를 학습했거나 재미를 수치 예측했다고 주장하지 않는다. 소스상의 유사성이 같은 재미를 보장하지도 않는다.

진행은 한 구간의 **현재 경험 문제 → 레퍼런스의 해결 방식 → 우리에게 맞춘 변경 → 작동 확인과 독립 경험 검토**를 완료했는지로 보고한다.
이번에는 세 산업팩과 보조 사례의 비교를 완료했지만, 이를 새 게임플레이 성과나 제품 완성률 증가로 계산하지 않는다.
현재 말할 수 있는 것은 대표 구간에서 대응 설계가 존재하며, 하나의 명확한 설명 누락과 두 학습 연결 검토 후보를 찾았다는 것이다. 전체 캠페인 점수는 산출하지 않는다.
