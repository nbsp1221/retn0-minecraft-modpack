// IV 24 reads /language/ from the mod JAR, bypassing Minecraft's resource packs.
// Update only its public Korean entries once the client has loaded the content packs.
// Retire these overrides when IV and IFS supply matching Korean strings.
ClientEvents.loggedIn(() => {
  const language = Java.loadClass('minecrafttransportsimulator.systems.LanguageSystem')
  const packs = Java.loadClass('minecrafttransportsimulator.packloading.PackParser')
  const labels = {
    'gui.config.controls.car.keyboard': '차량·보트 키보드',
    'gui.config.controls.car.joystick': '차량·보트 조이스틱',
    'gui.part_bench.fuel': '연료 용량 (mB): ',
    'iteminfo.engine.fuelconsumption': '연료 소비량 (mB/t): ',
    'iteminfo.engine.fueltype': '연료 분류: ',
    'iteminfo.engine.superchargerfuelconsumption': '과급기 연료 소비량 (mB/t): ',
    'iteminfo.engine.superchargerefficiency': '과급기 효율: ',
    'iteminfo.engine.hours': '가동 시간 (h): ',
    'gui.panel.trim_roll': '롤 트림',
    'gui.panel.trim_pitch': '피치 트림',
    'gui.panel.trim_yaw': '요 트림',
    'gui.panel.gear': '착륙장치',
    'gui.panel.autopilot': '자동 조종',
    'gui.panel.reverse': '역추력',
    'input.gear': '착륙장치',
    'input.yaw': '요',
    'input.yaw_l': '기수 왼쪽',
    'input.yaw_r': '기수 오른쪽',
    'input.pitch': '피치',
    'input.pitch_u': '기수 올리기',
    'input.pitch_d': '기수 내리기',
    'input.roll': '롤',
    'input.roll_l': '왼쪽 기울임',
    'input.roll_r': '오른쪽 기울임',
    'input.trim_yaw_l': '요 트림 좌',
    'input.trim_yaw_r': '요 트림 우',
    'input.trim_roll_l': '롤 트림 좌',
    'input.trim_roll_r': '롤 트림 우',
    'input.trim_pitch_u': '피치 트림 상',
    'input.trim_pitch_d': '피치 트림 하',
    'input.throttle_u': '스로틀 올림',
    'input.throttle_d': '스로틀 내림',
    'input.flaps_u': '플랩 올리기',
    'input.flaps_d': '플랩 내리기',
    'input.mouse_yoke': '마우스 조종',
    'input.changeview': '시점 전환',
    'input.js_inhibit': '조이스틱 끄기',
    'interact.fuelpump.nofuel': '주유기가 비었습니다. 양동이로 연료를 채우세요.',
    'interact.fuelpump.toofar': '주유기가 너무 멉니다. 차량 중앙에 더 가까이 두세요.',
    'interact.fuelpump.wrongtype': '차량에 남은 연료(%s)와 주유기의 연료가 다릅니다.',
    'interact.fuelpump.noengine': '먼저 엔진을 장착하세요. 엔진에 따라 쓰는 연료가 다릅니다.',
    'interact.fuelpump.wrongengines': '이 엔진에 맞지 않는 연료입니다. 엔진의 사용 연료를 확인하세요.',
    'interact.fuelpump.connect': '주유기를 연결했습니다. 연료가 늘지 않으면 차량 중앙에 더 가까이 두세요.',
    'interact.fuelpump.full': '연료 탱크가 가득 차서 주유기를 분리했습니다.',
    'interact.fuelpump.complete': '결제한 양만큼 주유했습니다.',
    'interact.fuelpump.empty': '주유기의 연료가 다 떨어져 주유를 멈췄습니다.',
    'interact.fuelpump.disconnect': '주유기를 분리했습니다.'
  }
  Object.keys(labels).forEach(key => {
    const entry = language.coreLanguageEntires.get(key)
    if (entry) entry.values.put('ko_kr', labels[key])
  })

  // IV 24 registers both "Takes Fluids" and "Uses no fuel" as iteminfo.engine.fluids.
  // Only the latter is in the map. Address the former by its public field.
  language.ITEMINFO_ENGINE_FLUIDS.values.put('ko_kr', '호환 유체: ')

  const names = {
    'mts.itembench': '부품 제작대',
    'mts.seatbench': '좌석·화물 제작대',
    'ifs.h145_rotor': 'H145 메인 로터',
    'ifs.lycoming_o235': '라이커밍 O-235-L2C 엔진',
    'ifs.turbomeca_arriel_1e2': '터보메카 아리엘 1E2 엔진',
    'ifs.rr_rb211_535c': '롤스로이스 RB211-535C 터보팬 엔진',
    'ifs.rr_rb211_535e': '롤스로이스 RB211-535E 터보팬 엔진',
    'ifs.pw2000': '프랫 앤드 휘트니 PW2000 터보팬 엔진',
    'ifs.hs_2bladea': '2엽 프로펠러 A형',
    'ifs.hs_2bladeb': '2엽 가변 피치 프로펠러 B형',
    'ifs.hs_3bladeb': '3엽 프로펠러 B형',
    'ifs.hs_3bladec': '해밀턴 스탠더드 3엽 프로펠러 C형',
    'ifs.wheel_main_modern': '현대식 주륜',
    'ifs.wheel_main_modern_fan': '현대식 주륜 (브레이크 냉각팬 장착)',
    'ifs.wheel_nose_modern': '현대식 전륜',
    'ifs.wheel_main_vintage': '구형 주륜',
    'ifs.wheel_main_vintage_thin': '구형 주륜 (좁은 폭)',
    'ifs.wheel_tail_vintage_thin': '소형 구형 바퀴'
  }
  const descriptions = {
    'mts.fuelpump': '양동이로 연료를 채운 뒤 차량에 연결하세요.',
    'ifs.lycoming_o235': '세스나 152용 수평대향 4기통 엔진 (3.82 L)\n사용 연료: 휘발유',
    'ifs.turbomeca_arriel_1e2': 'H145용 터빈 엔진 (원심식 압축기)\n사용 연료: 등유',
    'ifs.rr_rb211_535c': '보잉 757-200용 터보팬 엔진 (축류식 압축기)\n사용 연료: 등유'
  }
  // Preserve each livery's original model name and suffix. Share the description.
  const aircraft = {
    'ifs.cessna_152': '세스나 152는 단발 경비행기입니다.\nO-235 엔진에는 휘발유를 넣으세요.',
    'ifs.airbus_h145': '에어버스 H145는 쌍발 헬리콥터입니다.\n등유를 넣고 두 엔진을 차례로 시동하세요.',
    'ifs.boeing_757_200': '보잉 757-200은 쌍발 여객기입니다.\n기본 엔진은 RB211-535C이며 등유를 씁니다.\nRB211-535E나 PW2000으로 교체할 수 있습니다.'
  }
  const models = Object.keys(aircraft)
  packs.getAllPackItems().forEach(item => {
    const id = String(item.getRegistrationName())
    if (names[id]) item.languageName.values.put('ko_kr', names[id])
    if (descriptions[id]) item.languageDescription.values.put('ko_kr', descriptions[id])
    for (const model of models) {
      if (id === model || id.startsWith(model + '_')) {
        item.languageDescription.values.put('ko_kr', aircraft[model])
      }
    }
  })
})
