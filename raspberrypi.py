from flask import Flask, jsonify, request
import serial
import time

# ==========================================
# 1. 환경 설정 및 초기화
# ==========================================
app = Flask(__name__)

SERIAL_PORT = '/dev/ttyACM0'  # 피코 UART 연결 포트 (확인 후 수정)
BAUD_RATE = 115200
VALID_COMMANDS = ["CAN", "PLASTIC", "PAPER"]

# 피코와 시리얼 통신 연결
try:
    ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
    print(f"✅ 피코 통신 연결 성공: {SERIAL_PORT}")
    time.sleep(2)
except serial.SerialException:
    print(f"❌ 피코 통신 연결 실패: {SERIAL_PORT} 포트를 확인하세요.")
    ser = None

# ==========================================
# 2. 웹 서버 API 라우팅 (앱에서 접속할 주소)
# ==========================================

# 앱에서 http://라즈베리파이IP:5000/open/CAN 와 같이 접속했을 때 실행됨
@app.route('/open/<trash_type>', methods=['GET', 'POST'])
def open_door_api(trash_type):
    command = trash_type.upper()
    
    # 1) 유효한 명령인지 확인
    if command not in VALID_COMMANDS:
        return jsonify({"status": "error", "message": "알 수 없는 명령입니다."}), 400
        
    # 2) 피코가 연결되어 있는지 확인
    if ser is None or not ser.is_open:
        return jsonify({"status": "error", "message": "피코 보드와 연결이 끊어졌습니다."}), 500
        
    # 3) 피코로 명령 전송
    try:
        command_str = f"{command}\n"
        ser.write(command_str.encode('utf-8'))
        print(f">> 앱으로부터 명령 수신 및 피코로 전송 완료: [{command}]")
        
        # 앱에게 '성공적으로 열렸다'는 응답을 보냄
        return jsonify({"status": "success", "message": f"{command} 문 개방 명령 전송 완료"}), 200
        
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

# ==========================================
# 3. 서버 실행
# ==========================================
if __name__ == '__main__':
    print("▶ 스마트 쓰레기통 API 서버 가동 중... (포트: 5000)")
    # host='0.0.0.0'은 외부(앱)에서 접속할 수 있게 열어준다는 뜻
    app.run(host='0.0.0.0', port=5000)