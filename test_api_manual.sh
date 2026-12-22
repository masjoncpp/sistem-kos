#!/usr/bin/env bash
# Cek manual API Sistem Informasi Kos lewat curl.
# Jalankan server dulu di terminal lain:
#   python manage.py runserver
# Lalu jalankan skrip ini dari folder proyek (kos/).
# Skrip berhenti pada kegagalan pertama (set -e).
set -e

if [ -z "${SIMULATOR_HMAC_SECRET:-}" ] && [ -f .env ]; then
  SIMULATOR_HMAC_SECRET=$(grep -E '^SIMULATOR_HMAC_SECRET=' .env | tail -n 1 | cut -d'=' -f2- | tr -d '\r"'"'")
fi

if command -v python3 >/dev/null 2>&1 && python3 -c "pass" >/dev/null 2>&1; then
  PYTHON=python3
else
  PYTHON=python
fi

TMP_DIR=$(cygpath -m /tmp 2>/dev/null || echo /tmp)
BASE_URL="${BASE_URL:-http://127.0.0.1:8000}"
SIM_SECRET="${SIMULATOR_HMAC_SECRET:-dev-only-change-me-simulator-secret}"
LULUS=0
GAGAL=0

cek() {
  local nama="$1"
  local harap="$2"
  local dapat="$3"
  if [ "$harap" = "$dapat" ]; then
    echo "LULUS: $nama ($dapat)"
    LULUS=$((LULUS + 1))
  else
    echo "GAGAL: $nama (harap $harap, dapat $dapat)"
    GAGAL=$((GAGAL + 1))
  fi
}

KODE=$(curl -s -o "$TMP_DIR/kos_katalog.json" -w "%{http_code}" "$BASE_URL/api/kamar/")
cek "Katalog publik" 200 "$KODE"

KODE=$(curl -s -o /dev/null -w "%{http_code}" "$BASE_URL/api/auth/me")
cek "Me tanpa token" 401 "$KODE"

TOKEN_PEMILIK=$(curl -s -X POST "$BASE_URL/api/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"username": "pemilik", "password": "pemilik123"}' \
  | "$PYTHON" -c "import sys, json; print(json.load(sys.stdin)['access_token'])")
KODE=$(curl -s -o /dev/null -w "%{http_code}" "$BASE_URL/api/auth/me" \
  -H "Authorization: Bearer $TOKEN_PEMILIK")
cek "Login pemilik dan me" 200 "$KODE"

TOKEN_BUDI=$(curl -s -X POST "$BASE_URL/api/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"username": "budi", "password": "budi123"}' \
  | "$PYTHON" -c "import sys, json; print(json.load(sys.stdin)['access_token'])")

KODE=$(curl -s -o /dev/null -w "%{http_code}" -X POST "$BASE_URL/api/kamar/booking" \
  -H "Content-Type: application/json" \
  -d '{"kamar_id": 2, "nama": "Budi", "no_hp": "081234567890", "tanggal_survai": "2026-12-23T10:00:00+07:00"}')
cek "Booking tanpa token" 401 "$KODE"

KODE=$(curl -s -o "$TMP_DIR/kos_booking.json" -w "%{http_code}" -X POST "$BASE_URL/api/kamar/booking" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN_BUDI" \
  -d '{"kamar_id": 2, "nama": "Budi", "no_hp": "081234567890", "tanggal_survai": "2026-12-23T10:00:00+07:00"}')
cek "Booking sebagai penghuni" 201 "$KODE"

printf 'GIF89a\x01\x00\x01\x00\x80\x00\x00\x00\x00\x00\xff\xff\xff!\xf9\x04\x01\x00\x00\x00\x00,\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02D\x01\x00;' > "$TMP_DIR/kos_bukti.gif"
KODE=$(curl -s -o "$TMP_DIR/kos_manual.json" -w "%{http_code}" -X POST "$BASE_URL/api/tagihan/2/bayar-manual" \
  -H "Authorization: Bearer $TOKEN_BUDI" \
  -F "metode=MANUAL_TRANSFER" \
  -F "bukti=@$TMP_DIR/kos_bukti.gif;type=image/gif")
cek "Bayar manual tagihan Desember" 201 "$KODE"

TX_MANUAL_ID=$("$PYTHON" -c "import sys, json; print(json.load(sys.stdin)['id'])" < "$TMP_DIR/kos_manual.json")
curl -s -o /dev/null -X POST "$BASE_URL/api/tagihan/transaksi/$TX_MANUAL_ID/verifikasi" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN_PEMILIK" \
  -d '{"diterima": false, "alasan": "Uji jalur simulator"}'

KODE=$(curl -s -o "$TMP_DIR/kos_sim.json" -w "%{http_code}" -X POST "$BASE_URL/api/tagihan/simulator/bayar" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN_BUDI" \
  -d '{"tagihan_id": 2}')
cek "Simulator bayar" 201 "$KODE"
ORDER_SIM=$("$PYTHON" -c "import sys, json; print(json.load(sys.stdin)['order_id'])" < "$TMP_DIR/kos_sim.json")

PAYLOAD="{\"order_id\": \"$ORDER_SIM\", \"status\": \"settlement\", \"transaction_id\": \"SIM-MANUAL1\"}"
TANDA_TANGAN=$(printf '%s' "$PAYLOAD" | SIM_SECRET="$SIM_SECRET" "$PYTHON" -c "import sys, hmac, hashlib, os; print('sha512=' + hmac.new(os.environ['SIM_SECRET'].encode(), sys.stdin.buffer.read(), hashlib.sha512).hexdigest())")
KODE=$(curl -s -o /dev/null -w "%{http_code}" -X POST "$BASE_URL/api/tagihan/simulator/webhook" \
  -H "Content-Type: application/json" \
  -H "X-Simulator-Signature: $TANDA_TANGAN" \
  -d "$PAYLOAD")
cek "Webhook simulator tanda tangan benar" 200 "$KODE"

KODE=$(curl -s -o /dev/null -w "%{http_code}" -X POST "$BASE_URL/api/tagihan/simulator/webhook" \
  -H "Content-Type: application/json" \
  -H "X-Simulator-Signature: sha512=abcdefpalsu" \
  -d "$PAYLOAD")
cek "Webhook simulator tanda tangan salah" 403 "$KODE"

KODE=$(curl -s -o /dev/null -w "%{http_code}" -X PATCH "$BASE_URL/api/kamar/booking/1/konfirmasi" \
  -H "Authorization: Bearer $TOKEN_BUDI")
cek "Konfirmasi booking oleh penghuni" 403 "$KODE"

KODE=$(curl -s -o /dev/null -w "%{http_code}" "$BASE_URL/api/docs")
cek "Swagger docs" 200 "$KODE"

echo "Hasil: $LULUS lulus, $GAGAL gagal"
if [ "$GAGAL" -gt 0 ]; then
  exit 1
fi
