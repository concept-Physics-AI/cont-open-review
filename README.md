# cont-open-review

ConT 화면 검토용 정적 사이트입니다. 기존 공개 사이트(`concept-Physics-AI/cont-open`의 Pages)와 별개이며 그쪽에 영향을 주지 않습니다.

- 계산 서버는 연결하지 않습니다. 서버가 필요한 동작은 '연결 필요'로 표시됩니다.
- `reviews.yaml`의 검토 SHA마다 `/<짧은SHA>/` 아래에 index·physics·fab·physics-work.html, `SHA.txt`, `MANIFEST.json`을 둡니다. 루트 `index.html`은 검토 목록과 개발 범위(포함·미포함)입니다.
- `MANIFEST.json`은 그 묶음의 파일·바이트·sha256과 묶음 해시입니다. 배포된 파일과 대조할 수 있습니다.
- 소스는 공개 저장소 `cont-open`의 지정 SHA뿐이고 비밀값은 쓰지 않습니다.
