#!/usr/bin/env python3
import os
import sys
import time
import json
import urllib.parse
from typing import List, Dict, Any

import requests
from dotenv import load_dotenv
import subprocess

SEOUL_API_BASE = "http://swopenapi.seoul.go.kr/api/subway"


def load_env() -> None:
	load_dotenv(dotenv_path=os.path.join(os.getcwd(), ".env"), override=False)
	# env.sample 이름을 쓰는 경우도 로드 보조
	if not os.getenv("SEOUL_OPEN_API_KEY"):
		load_dotenv(dotenv_path=os.path.join(os.getcwd(), "env.sample"), override=False)


def macos_notify(title: str, message: str) -> None:
	# macOS 알림 (osascript). 긴 메시지/줄바꿈은 축약 및 공백으로 치환
	clean = " ".join((message or "").split())
	if len(clean) > 235:
		clean = clean[:232] + "..."
	# 셸을 거치지 않고 직접 인자로 전달 (따옴표 이슈 방지)
	title_esc = (title or "").replace('"', '\\"')
	msg_esc = (clean or "").replace('"', '\\"')
	applescript = f'display notification "{msg_esc}" with title "{title_esc}"'
	try:
		subprocess.run(["osascript", "-e", applescript], check=False)
	except Exception:
		pass


def fetch_arrivals(api_key: str, station_name: str) -> List[Dict[str, Any]]:
	# 문서: 실시간 지하철 도착정보 (subway) - JSON
	# URL: http://swopenapi.seoul.go.kr/api/subway/{KEY}/json/realtimeStationArrival/0/40/{STATION}
	url = f"{SEOUL_API_BASE}/{urllib.parse.quote(api_key)}/json/realtimeStationArrival/0/40/{urllib.parse.quote(station_name)}"
	r = requests.get(url, timeout=8)
	r.raise_for_status()
	data = r.json()
	if data.get("errorMessage", {}).get("status") != 200 and "realtimeArrivalList" not in data:
		raise RuntimeError(f"API 오류: {data}")
	return data.get("realtimeArrivalList", [])


def filter_arrivals(rows: List[Dict[str, Any]], updown: str | None, minutes_ahead: int) -> List[Dict[str, Any]]:
	updown_norm = (updown or "").strip()
	result: List[Dict[str, Any]] = []
	for row in rows:
		# updnLine: 상행, 하행, 외선, 내선 등
		if updown_norm and updown_norm not in (row.get("updnLine") or ""):
			continue
		# barvlDt: 도착까지 남은 초 (문자열)
		try:
			seconds_left = int(row.get("barvlDt") or "0")
		except ValueError:
			continue
		if seconds_left <= 0:
			continue
		if seconds_left <= minutes_ahead * 60:
			result.append(row)
	return result


def format_message(station_name: str, items: List[Dict[str, Any]]) -> str:
	if not items:
		return f"{station_name}역: {os.getenv('HOME_UPDOWN','')} {os.getenv('HOME_LINE_NAME','')} 근처 도착 예정 열차 없음"
	lines: List[str] = [f"{station_name}역 도착 예정"]
	for row in items[:5]:
		train_line = row.get("trainLineNm") or ""
		dir_text = row.get("updnLine") or ""
		when = row.get("arvlMsg2") or row.get("arvlMsg3") or ""
		mins = int(int(row.get("barvlDt") or "0") / 60)
		lines.append(f"- {dir_text} {train_line} | 약 {mins}분 | {when}")
	return "\n".join(lines)


def main() -> None:
	load_env()
	api_key = os.getenv("SEOUL_OPEN_API_KEY")
	station_name = os.getenv("HOME_STATION_NAME", "신도림")
	updown = os.getenv("HOME_UPDOWN", "")
	minutes_ahead = int(os.getenv("ALERT_MINUTES_AHEAD", "12"))

	if not api_key:
		print("SEOUL_OPEN_API_KEY 가 필요합니다. env.sample 또는 .env를 설정하세요.")
		sys.exit(1)

	try:
		rows = fetch_arrivals(api_key, station_name)
		items = filter_arrivals(rows, updown, minutes_ahead)
		msg = format_message(station_name, items)
		print(msg)
		macos_notify("지하철 알림", msg)
	except Exception as e:
		err = f"지하철 알림 실패: {e}"
		print(err, file=sys.stderr)
		macos_notify("지하철 알림", err)


if __name__ == "__main__":
	main() 