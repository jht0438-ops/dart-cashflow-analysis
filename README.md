# OpenDART 영업현금흐름 분석

기존 분석 기능은 유지하고 데이터 조회만 SQLite 방식으로 변경한 버전입니다.

## 실행 순서
1. `DB_생성하기.bat` 실행
2. OpenDART API 키 입력
3. `financial.db` 생성 완료 확인
4. GitHub에 `app.py`, `financial.db`, `requirements.txt`, `README.md`, `.gitignore` 업로드

배포된 앱은 OpenDART API를 호출하지 않습니다.
