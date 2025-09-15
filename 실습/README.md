# 서울시 지하철 실시간 도착 알림

## 개요
- 서울시 열린데이터포털 실시간 지하철 도착정보 API를 사용해 지정한 역/방향 기준으로 곧 도착할 열차를 macOS 알림으로 띄웁니다.

## 준비물
- 서울시 열린데이터포털 일반 인증키(Decoding된 값)
- macOS (알림 표시용)

## 설치
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 환경변수 설정
- `env.sample`을 참고해 `.env` 생성 후 값 입력
```bash
cp env.sample .env
# 편집: SEOUL_OPEN_API_KEY, HOME_STATION_NAME, HOME_UPDOWN, ALERT_MINUTES_AHEAD
```

## 수동 실행
```bash
python subway_alert.py
```

## 자동 실행 (macOS launchd)
```bash
mkdir -p ~/Library/LaunchAgents
cp com.jaegoo.subway.alert.plist ~/Library/LaunchAgents/
launchctl unload ~/Library/LaunchAgents/com.jaegoo.subway.alert.plist 2>/dev/null || true
launchctl load ~/Library/LaunchAgents/com.jaegoo.subway.alert.plist
launchctl list | grep subway.alert || true
```

## 필터 작동 방식
- `HOME_UPDOWN`이 설정된 경우(예: 상행/하행/내선/외선) 해당 텍스트가 포함된 열만 표시합니다.
- `ALERT_MINUTES_AHEAD` 분 이내로 도착 예정(`barvlDt` 초 값 기준)이면 알림 목록에 포함됩니다. 