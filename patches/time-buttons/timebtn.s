# GTA VI 01.002.001 - "Time buttons" (XML).
#   L3 + D-pad Right : clock +2 h            L3 + D-pad Left : clock -2 h
#   (steps from the last hour these buttons set, not the live clock; the first press
#    counts from 12:00, so it gives 14:00 or 10:00)
# Hook 0x0191bf2c (6-byte `je 0x191c835`), the per-frame site the VI-Patch payload uses
# for its Weather / Time of Day requests (proven safe in XML by the Daytime button).
# Clock call is the payload's own (VI-Patch 1.7, request cave 0x8F69400). Weather was removed:
# its request crashed the game on the console.
# Absolute addresses: the game is at fixed base 0x400000, XML address == runtime address.
# Build: python3 build.py   (prints the two XML lines; needs clang)
.intel_syntax noprefix
.text
start:
.set ORG,      0x0936a600
.set PAD,      start + (0x0E463660 - ORG)   # buttons held
.set LAST,     start + (0x0EBC7F40 - ORG)   # bss: combos held last frame (bits 0-3)
.set TD_HOUR,  start + (0x0EBC7F4C - ORG)   # bss: last hour set by the buttons + 1 (0 = none)
.set LOCK,     start + (0x0B2785D0 - ORG)
.set F_LOCK,   start + (0x00401050 - ORG)
.set F_UNLOCK, start + (0x00401000 - ORG)
.set F_SETCLK, start + (0x0577AFD0 - ORG)   # (hour, 0, 0)
.set BACK_JE,  start + (0x0191C835 - ORG)
.set BACK,     start + (0x0191BF32 - ORG)
.set L3,  0x0200
.set RT,  0x2000
.set LT,  0x8000

  pushfq                      # same 12 saves as the payload's cave: keeps its stack alignment
  push rax
  push rcx
  push rdx
  push rsi
  push rdi
  push r8
  push r9
  push r10
  push r11
  push rbx
  push r12

# --- which combos are held, and which were newly pressed this frame -> r12d
  mov ecx, dword ptr [rip + PAD]
  xor edx, edx
  mov eax, ecx
  and eax, L3|RT
  cmp eax, L3|RT
  jne 1f
  or edx, 1
1:mov eax, ecx
  and eax, L3|LT
  cmp eax, L3|LT
  jne 4f
  or edx, 2
4:movzx eax, byte ptr [rip + LAST]
  mov byte ptr [rip + LAST], dl
  not eax
  and edx, eax
  mov r12d, edx

# --- time: +/-2 h from the last hour set here (TD_HOUR = hour + 1, 0 = none yet -> 12)
  test r12b, 3
  jz .Ldone
  mov eax, dword ptr [rip + TD_HOUR]
  test eax, eax
  jnz .Lhave
  mov eax, 13
.Lhave:
  dec eax
  test r12b, 1
  jz .Lnoplus
  add eax, 2
.Lnoplus:
  test r12b, 2
  jz .Lnominus
  sub eax, 2
.Lnominus:
  add eax, 24                 # -2..25 -> 22..49, then mod 24
  xor edx, edx
  mov ecx, 24
  div ecx
  mov ebx, edx
  lea eax, [rdx + 1]
  mov dword ptr [rip + TD_HOUR], eax
  lea rdi, [rip + LOCK]
  call F_LOCK
  mov edi, ebx
  xor esi, esi
  xor edx, edx
  call F_SETCLK
  lea rdi, [rip + LOCK]
  call F_UNLOCK

.Ldone:
  pop r12
  pop rbx
  pop r11
  pop r10
  pop r9
  pop r8
  pop rdi
  pop rsi
  pop rdx
  pop rcx
  pop rax
  popfq
  je BACK_JE                  # the instruction the hook replaced
  jmp BACK

