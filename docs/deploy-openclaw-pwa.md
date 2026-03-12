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

## 6. 도메인 없이 24/7 접속하려면: Tailscale Serve
- 공개 인터넷 전체에 여는 대신, 내 Tailscale 기기들만 접속하는 방식이다.
- 각 휴대폰/태블릿/노트북에 Tailscale 앱을 설치하고 같은 계정으로 로그인하면 된다.
- VPS에서는 아래처럼 Star Office UI(19000)를 Tailscale HTTPS 주소로 노출한다.

```bash
curl -fsSL https://tailscale.com/install.sh | sh
sudo systemctl enable --now tailscaled
sudo tailscale up
sudo tailscale serve --bg http://127.0.0.1:19000
sudo tailscale serve status
```

- 이후 표시되는 `https://<node>.<tailnet>.ts.net` 주소를 브라우저 북마크나 홈 화면에 추가해서 쓴다.
- 재부팅 후에도 `star-office-ui.service`와 `tailscaled`가 살아 있으면 계속 접속 가능하다.

## 7. OpenClaw / Telegram 작업을 UI에 반영하려면
- Star Office UI는 작업을 직접 실행하지 않고, OpenClaw가 상태를 푸시하면 그 상태를 그려 준다.
- 따라서 Telegram으로 OpenClaw에 일을 시킨 뒤에도, OpenClaw 쪽에서 아래 브리지 호출을 해 주면 UI가 따라 움직인다.
- 이 저장소에는 바로 쓸 수 있는 헬퍼 스크립트가 이미 들어 있다.

```bash
scripts/push-openclaw-state.sh <bridge_url> <bridge_secret> <agent_id> [display_name] [state_key] [detail] [model]
```

예시:

```bash
scripts/push-openclaw-state.sh https://office.example.com "$STAR_OFFICE_BRIDGE_SECRET" mapi "Mapi" writing "텔레그램 작업 처리 중" "GPT-5.4"
scripts/push-openclaw-state.sh https://office.example.com "$STAR_OFFICE_BRIDGE_SECRET" mapi "Mapi" syncing "응답 내용 정리 중" "GPT-5.4"
scripts/push-openclaw-state.sh https://office.example.com "$STAR_OFFICE_BRIDGE_SECRET" mapi "Mapi" idle "대기 중입니다" "GPT-5.4"
```

- OpenClaw 쪽 훅 권장 흐름:
  - 작업 시작: `writing` 또는 `executing`
  - 조사/검색: `researching`
  - 응답 정리/동기화: `syncing`
  - 예외 발생: `error`
  - 작업 종료: `idle`
- 현재 워크스페이스에는 OpenClaw 본체 저장소가 없어서, 실제 Telegram 훅 코드는 거기서 연결해야 한다.
- 아직 첫 푸시가 오지 않은 에이전트도 목록에 미리 보이게 하려면 `agents-state.sample.json` 구조를 참고해 `agents-state.json`을 시드해 둘 수 있다.
