# cpu_sim.py

class CPU():
    def __init__(self):
        self.HLT = False
        self.IRQ = False

        self.mem_size = 0xFFFF
        self.mem = bytearray(self.mem_size + 0x01)

        #registers
        self.PC = 0x0000
        self.SP = 0xFF
        self.A = 0x00
        self.X = 0x00
        self.Y = 0x00

        #flags
        self.Z = False
        self.S = False
        self.C = False
        self.V = False
        
        #addresses
        self.mem[0x1EA0] = 0x60 #OUTCH

        #rom
        self.ROM = [
    0xA2, 0xFF,       # LDX #$FF
    0x9A,             # TXS
    0xA0, 0x00,       # LDY #$00
    0xB9, 0x12, 0x00, # LDA $0016,Y
    0xF0, 0x07,       # BEQ $0013
    0x20, 0xA0, 0x1E, # JSR $1EA0
    0xC8,             # INY
    0xD0, 0xF5,       # BNE $E007
    0x00,             # BRK
    0x00,             # BRK (safety)

    # String "HELLO, WORLD!", 0
    0x48, 0x45, 0x4C, 0x4C, 0x4F, 0x2C, 0x20,
    0x57, 0x4F, 0x52, 0x4C, 0x44, 0x21, 0x00,
]

        for i, b in enumerate(self.ROM):
            self.mem[0x0000 + i] = b

    def dump_memory(self, start : int, end : int = None) -> None:
        if end is None:
            end = start

        for i in range(start, end + 0x01):
            if i == start: # initial address label
                print(f"{i:04X}: ", end="") 
            elif i % 16 == 0:  # divide into sections
                print()
                print(f"{i:04X}: ", end="")

            print(f"{self.mem[i]:02X} ", end="") # print byte as 2-digit uppercase hex + space

        print()  # final newline


    def Monitor(self):
        while not self.HLT:
            user_input = input(">").strip().upper()
            user_input.upper()

            match user_input:
                case "R":
                    self.Run()
                    #HLT = True
                case "":
                    continue
                case "Q":
                    self.HLT = True
                case _:
                    if "." in user_input:
                        index_user_input = user_input.find(".")
                        beginning_address = user_input[:index_user_input]
                        end_address = user_input[(index_user_input + 1):]

                        self.dump_memory(int(beginning_address, 16), int(end_address, 16)) #we convert to hex
                        selected_address = beginning_address
                    else:
                        self.dump_memory(int(user_input, 16)) #we convert to hex
                        selected_address = user_input
                    
    def update_zn_flags(self, r: int):
        r &= 0xFF
        self.Z = (r == 0)
        self.S = (r & 0x80) != 0


    def Run(self):
        while not self.IRQ:

            val = self.mem[self.PC]
            match val:
                case 0x00:   # BRK / stop
                    self.IRQ = True
                    return
                
                case 0xA9:   # LDA immediate
                    
                    self.A = self.mem[(self.PC + 1) & self.mem_size]
                    self.update_zn_flags(self.A)
                    self.PC = (self.PC + 2) & 0xFFFF

                case 0xA2: #LDX

                    self.X = self.mem[(self.PC + 1) & self.mem_size]
                    self.update_zn_flags(self.X)
                    self.PC = (self.PC + 2) & 0xFFFF

                case 0x9A: #TXS

                    self.SP = self.X

                    self.PC = (self.PC + 1) & 0xFFFF

                case 0xA0: #LDY

                    self.Y = self.mem[(self.PC + 1) & self.mem_size]

                    self.PC += 0x02

                case 0xB9: #LDA absolute y
                    lo = self.mem[(self.PC + 1) & self.mem_size]  # low byte
                    hi = self.mem[(self.PC + 2) & self.mem_size] # high byte

                    addr = ((hi << 8) | (lo))  # 0xHHLL

                    self.A = self.mem[addr + self.Y]

                    self.update_zn_flags(self.A)  

                    self.PC = (self.PC + 3) & 0xFFFF

                case 0xC8: #INY

                    self.Y = (self.Y + 0x01) & 0xFF

                    self.update_zn_flags(self.Y)

                    self.PC = (self.PC + 1) & 0xFFFF

                case 0xD0: #BNE (branch if not equal to zero)
                    jmp_offset = self.mem[(self.PC + 1) & self.mem_size] 

                    #check if signed offset
                    if jmp_offset & 0x80: jmp_offset -= 0x100

                    self.PC = (self.PC + 2) & 0xFFFF

                    if not self.Z: self.PC = (self.PC + jmp_offset) & 0xFFFF

                case 0xF0: #BEQ (branch if equal to zero)
                    jmp_offset = self.mem[(self.PC + 1) & self.mem_size] 

                    #check if signed offset
                    if jmp_offset & 0x80: jmp_offset -= 0x100

                    self.PC = (self.PC + 2) & 0xFFFF

                    if self.Z: self.PC = (self.PC + jmp_offset) & 0xFFFF


                case 0x8D:   # STA absolute
                    #with wrap around
                    lo = self.mem[(self.PC + 1) & self.mem_size]  # low byte
                    hi = self.mem[(self.PC + 2) & self.mem_size] # high byte

                    jmp_addr = (hi << 8) | (lo)  # 0xHHLL
                    self.mem[jmp_addr] = self.A

                    self.PC += 0x03

                case 0x4C: #JMP Unconditional
                    lo = self.mem[(self.PC + 1) & self.mem_size]  # low byte
                    hi = self.mem[(self.PC + 2) & self.mem_size] # high byte

                    jmp_addr = (hi << 8) | (lo)  # 0xHHLL
                    
                    self.PC = jmp_addr
                case 0x20: #JSR jmp subroutine
                    lo = self.mem[(self.PC + 1) & self.mem_size]  # low byte
                    hi = self.mem[(self.PC + 2) & self.mem_size] # high byte
                    
                    jmp_addr = (hi << 8) | (lo)  # 0xHHLL

                    self.PC += 0x02
                    
                    #push hi byte
                    self.mem[0x0100 + self.SP] = (self.PC >> 8) & 0xFF
                    self.SP -= 0x01

                    #push lo byte
                    self.mem[0x0100 + self.SP] = self.PC & 0xFF
                    self.SP -= 0x01

                     # special hook: JSR $1EA0 = "print character"
                    if jmp_addr == 0x1EA0:
                        print(chr(self.A & 0x7F), end="", flush=True)

                        #emulate quick return
                        self.SP = (self.SP + 1) & 0xFF; lo = self.mem[0x0100 + self.SP]
                        self.SP = (self.SP + 1) & 0xFF; hi = self.mem[0x0100 + self.SP]

                        self.PC = (((hi << 8) | lo) + 1) & 0xFFFF
                    else:


                        self.PC = jmp_addr

                case 0x60:  # RTS
                    # pull low, then high from $0100 + SP (SP increments)
                    self.SP = (self.SP + 1) & 0xFF; lo = self.mem[0x0100 + self.SP]
                    self.SP = (self.SP + 1) & 0xFF; hi = self.mem[0x0100 + self.SP]
                    self.PC = (((hi << 8) | lo) + 1) & 0xFFFF

                case 0x69: #ADC add with carry
                    m = self.mem[(self.PC + 1) & 0xFFFF]
                    carry_in = 1 if self.C else 0
                    s = self.A + m + carry_in
                    self.C = s > 0xFF
                    result = s & 0xFF
                    self.V = (~(self.A ^ m) & (self.A ^ result) & 0x80) != 0
                    self.A = result
                    self.update_zn_flags(self.A)
                    self.PC = (self.PC + 2) & 0xFFFF

                case 0xFF:   # custom trap
                    self.IRQ = False
                    
                case _:      # default
                    print(f"Unknown opcode {val:02X}")

            

if __name__ == "__main__":
    cpu = CPU()
    cpu.Monitor()