import machine
import time
import sys

# ==========================================
# 1. HX711 로드셀 클래스
# ==========================================
class HX711:
    def __init__(self, dout_pin, pd_sck_pin):
        self.pSCK = machine.Pin(pd_sck_pin, machine.Pin.OUT)
        self.pOUT = machine.Pin(dout_pin, machine.Pin.IN)
        self.pSCK.value(0)
        self.offset = 0
        self.scale = 1.0

    def read(self):
        while self.pOUT.value() == 1:
            pass
        count = 0
        for i in range(24):
            self.pSCK.value(1)
            count = count << 1
            self.pSCK.value(0)
            if self.pOUT.value() == 1:
                count += 1
        self.pSCK.value(1)
        count = count ^ 0x800000
        self.pSCK.value(0)
        return count

    def read_average(self, times=3):
        sum_val = 0
        for _ in range(times):
            sum_val += self.read()
            time.sleep_ms(10)
        return sum_val / times

    def get_weight(self, times=3):
        val = self.read_average(times)
        return (val - self.offset) / self.scale

# ==========================================
# 2. 하드웨어 핀 설정 및 초기화
# ==========================================

# 초음파 센서
TRIG_PIN = machine.Pin(16, machine.Pin.OUT)
ECHO_PIN = machine.Pin(17, machine.Pin.IN)

# 로드셀
hx = HX711(dout_pin=14, pd_sck_pin=15)
hx.offset = 838000  # 캘리브레이션 측정 기준값(Offset)
hx.scale = 420.5    # 캘리브레이션 변환 비율(Scale)

# 서보 모터 (50Hz)
servo_can = machine.PWM(machine.Pin(18))
servo_plastic = machine.PWM(machine.Pin(19))
servo_paper = machine.PWM(machine.Pin(20))

servo_can.freq(50)
servo_plastic.freq(50)
servo_paper.freq(50)

# ==========================================
# 3. 구동 함수
# ==========================================

def get_distance():
    TRIG_PIN.value(0)
    time.sleep_us(2)
    TRIG_PIN.value(1)
    time.sleep_us(10)
    TRIG_PIN.value(0)
    
    while ECHO_PIN.value() == 0:
        pulse_start = time.ticks_us()
    while ECHO_PIN.value() == 1:
        pulse_end = time.ticks_us()
        
    pulse_duration = time.ticks_diff(pulse_end, pulse_start)
    return pulse_duration * 0.0343 / 2

def move_servo(servo_obj, angle):
    duty = int(40 + (angle / 180) * 75)
    servo_obj.duty_u16(int(duty * 65535 / 100))
    time.sleep(0.3)

def open_door(trash_type):
    print(f">> [{trash_type}] 도어 개방")
    
    if trash_type == "CAN":
        target_servo = servo_can
    elif trash_type == "PLASTIC":
        target_servo = servo_plastic
    elif trash_type == "PAPER":
        target_servo = servo_paper
    else:
        return
        
    # 도어 개방 (90도 기준)
    move_servo(target_servo, 90) 
    time.sleep(2)
    
    # 도어 폐쇄 (원위치 0도)
    move_servo(target_servo, 0)
    print(f"<< [{trash_type}] 도어 폐쇄\n")

# ==========================================
# 4. 메인 루프
# ==========================================
print("▶ 분류 시스템 부팅 완료")

# 도어 초기 상태 설정 (0도)
move_servo(servo_can, 0)
move_servo(servo_plastic, 0)
move_servo(servo_paper, 0)

while True:
    try:
        # 거리 측정
        dist = get_distance()
        
        # 10cm 이내 투척물 감지
        if dist < 10:
            print(f"\n--- 투척물 감지 (거리: {dist:.1f}cm) ---")
            
            # 무게 측정
            weight = hx.get_weight(times=3)
            print(f"측정 무게: {weight:.1f}g")
            
            # 메인 서버(UART) 명령 수신 대기
            command = sys.stdin.readline().strip().upper() 
            print(f"수신 명령: {command}")
            
            # 수신 명령 기반 도어 제어
            if command in ["CAN", "PLASTIC", "PAPER"]:
                open_door(command)
            else:
                print("⚠️ 미분류 투척물 처리")
            
            # 분류 완료 후 대기
            time.sleep(2)
            
        # 초음파 센서 딜레이
        time.sleep(0.3)
        
    except KeyboardInterrupt:
        print("\n프로그램 종료")
        break