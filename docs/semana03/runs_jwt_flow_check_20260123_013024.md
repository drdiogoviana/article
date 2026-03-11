# Runs — JWT Flow Check (20260123_013024)

## Token (safe)
- jwt_len: 798
- jwt_sha256: 285d349416ff10b93ca7f5d64c180de90373e7d25acfc1c2d382fd0b960ed3ee

## Origem usada (principal)
- origin_main: https://c747208a-eb27-4b09-becd-9a16c0c49252.lovableproject.com

## Recursos criados
- folder_name: zz_jwt_test_20260123_013024
- folder_id: 446afc38adc244d991d7977d6068cdab
- conversation_id: f0031da08d0d49699787dd57a518b71b
- message_id: 6926d60d853b41e483964ed37e74c5fa

## Critérios
- /v1/me: PASS
- /v1/folders (GET + POST + GET): PASS
- /folders/:id/conversations (GET + POST): PASS
- /conversations/:id/messages (GET + POST): PASS

## Logs
- exec log: docs/semana03/exec_logs/jwt_flow_check_20260123_013024.log
