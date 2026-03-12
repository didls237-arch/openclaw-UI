# OpenClaw + Star Office UI 배포 메모

## 1. 환경 변수
- `STAR_OFFICE_ENV=production`
- `FLASK_SECRET_KEY=<길고 랜덤한 세션 시크릿>`
- `STAR_OFFICE_ADMIN_PASSWORD=<관리자 로그인 비밀번호>`
- `STAR_OFFICE_BRIDGE_SECRET=<OpenClaw 브리지 전용 시크릿>`
- `ASSET_DRAWER_PASS=<방 꾸미기 패널 비밀번호>`
- `STAR_BACKEND_PORT=19000`

## 2. systemd 예시
```ini
[Unit]
Description=Star Office UI
After=network.target

[Service]
Type=simple
WorkingDirectory=/opt/star-office-ui
EnvironmentFile=/opt/star-office-ui/.env
ExecStart=/usr/bin/python3 backend/app.py
Restart=always
RestartSec=5
User=your-user

[Install]
WantedBy=multi-user.target
```

## 3. Cloudflare Tunnel 예시
```yaml
tunnel: openclaw-office
credentials-file: /etc/cloudflared/openclaw-office.json

ingress:
  - hostname: your-tunnel-subdomain.trycloudflare.com
    service: http://127.0.0.1:19000
  - service: http_status:404
```

## 4. OpenClaw 상태 푸시
- 작업 시작 시 `scripts/push-openclaw-state.sh <url> <secret> <agent_id> <name> writing "작업 설명"`
- 조사 중일 때 `researching`
- 코드 실행/구현은 `coding` 또는 `executing`
- 회의/콜 상태는 `meeting` 또는 `syncing`
- 작업 종료 시 `idle`

## 5. 운영 체크리스트
- 외부에는 Cloudflare Tunnel URL만 공개
- `/auth/login`은 관리자 비밀번호로만 접근
- `/api/openclaw/agent-state`는 브리지 시크릿으로만 호출
- 휴대폰에서는 홈 화면에 추가해 PWA처럼 실행
