default rel
global main

extern fopen
extern getline
extern strtoll
extern __errno_location
extern fclose
extern free
extern printf
extern ferror

section .rodata
    file_mode   db "r", 0
    fmt_result  db "%s: %ld", 10, 0
    fmt_error   db "%s: файл испорчен", 10, 0
    fmt_usage   db "Использование: %s <имя_файла>", 10, 0

section .bss
    line_ptr    resq 1
    line_cap    resq 1
    sum_x       resq 1
    sum_y       resq 1
    count_x     resq 1
    count_y     resq 1

section .text

; int main(int argc, char **argv)
main:
    push rbp
    mov  rbp, rsp
    push rbx
    push r12

    cmp  rdi, 2
    jne  .usage

    mov  rbx, [rsi + 8]             ; argv[1] — имя входного файла

    ; Открываем файл через стандартную библиотеку C.
    mov  rdi, rbx
    lea  rsi, [rel file_mode]
    call fopen
    test rax, rax
    jz   .corrupt_without_close
    mov  r12, rax                   ; FILE *

    ; Читаем и разбираем первую строку (массив x).
    lea  rdi, [rel line_ptr]
    lea  rsi, [rel line_cap]
    mov  rdx, r12
    call getline
    test rax, rax
    jle  .corrupt_with_close

    mov  rdi, [rel line_ptr]
    lea  rsi, [rel sum_x]
    lea  rdx, [rel count_x]
    call parse_line
    test eax, eax
    jnz  .corrupt_with_close

    ; Читаем и разбираем вторую строку (массив y).
    lea  rdi, [rel line_ptr]
    lea  rsi, [rel line_cap]
    mov  rdx, r12
    call getline
    test rax, rax
    jle  .corrupt_with_close

    mov  rdi, [rel line_ptr]
    lea  rsi, [rel sum_y]
    lea  rdx, [rel count_y]
    call parse_line
    test eax, eax
    jnz  .corrupt_with_close

    ; После двух строк дополнительных строк быть не должно.
    lea  rdi, [rel line_ptr]
    lea  rsi, [rel line_cap]
    mov  rdx, r12
    call getline
    test rax, rax
    jge  .corrupt_with_close        ; даже пустая третья строка — лишняя

    ; Отличаем нормальный EOF от ошибки чтения.
    mov  rdi, r12
    call ferror
    test eax, eax
    jnz  .corrupt_with_close

    ; Количество элементов должно быть одинаковым и ненулевым.
    mov  rax, [rel count_x]
    test rax, rax
    jz   .corrupt_with_close
    cmp  rax, [rel count_y]
    jne  .corrupt_with_close

    ; sum(x[i] - y[i]) = sum(x) - sum(y).
    mov  rax, [rel sum_x]
    sub  rax, [rel sum_y]
    jo   .corrupt_with_close        ; переполнение знакового 64-битного результата

    ; Целочисленное знаковое деление на количество пар.
    cqo
    idiv qword [rel count_x]

    ; Вывод: <имя_файла>: <среднее>
    mov  rdx, rax
    mov  rdi, fmt_result
    mov  rsi, rbx
    xor  eax, eax
    call printf

    jmp  .cleanup_success

.corrupt_with_close:
    mov  rdi, fmt_error
    mov  rsi, rbx
    xor  eax, eax
    call printf

    mov  rdi, r12
    call fclose
    mov  rdi, [rel line_ptr]
    call free
    mov  eax, 1
    jmp  .return

.corrupt_without_close:
    mov  rdi, fmt_error
    mov  rsi, rbx
    xor  eax, eax
    call printf
    mov  rdi, [rel line_ptr]
    call free
    mov  eax, 1
    jmp  .return

.cleanup_success:
    mov  rdi, r12
    call fclose
    mov  rdi, [rel line_ptr]
    call free
    xor  eax, eax
    jmp  .return

.usage:
    mov  rbx, [rsi]                 ; argv[0]
    mov  rdi, fmt_usage
    mov  rsi, rbx
    xor  eax, eax
    call printf
    mov  eax, 1

.return:
    pop  r12
    pop  rbx
    pop  rbp
    ret


; parse_line(char *line, int64_t *sum_out, uint64_t *count_out)
;
; Разбирает одну строку десятичных целых чисел, разделённых запятыми.
; Допускает пробелы, табуляции и CR/LF вокруг чисел и разделителей.
; Возвращает EAX = 0 при успехе, EAX = 1 при ошибке.
; Сумма и количество записываются по переданным указателям.
;
; strtoll используется для проверки диапазона int64_t.
parse_line:
    push rbp
    mov  rbp, rsp
    push rbx
    push r12
    push r13
    push r14
    push r15
    sub  rsp, 8                     ; выравнивание стека перед вызовами libc

    mov  r12, rdi                   ; текущая позиция в строке
    mov  r13, rsi                   ; адрес суммы
    mov  r14, rdx                   ; адрес количества
    mov  qword [r13], 0
    mov  qword [r14], 0

    ; Пропускаем пробелы в начале строки.
.skip_initial:
    mov  al, [r12]
    cmp  al, ' '
    je   .initial_advance
    cmp  al, 9                      ; TAB
    je   .initial_advance
    cmp  al, 13                     ; CR
    je   .initial_advance
    cmp  al, 10                     ; LF
    je   .initial_advance
    jmp  .check_first_value

.initial_advance:
    inc  r12
    jmp  .skip_initial

.check_first_value:
    cmp  byte [r12], 0
    je   .parse_error               ; пустая строка

.parse_number:
    ; Сбрасываем errno перед strtoll.
    call __errno_location
    mov  dword [rax], 0

    ; long long strtoll(const char *nptr, char **endptr, int base)
    mov  rdi, r12
    lea  rsi, [rbp - 48]             ; локальная переменная endptr
    mov  edx, 10
    call strtoll
    mov  r15, rax                   ; разобранное число

    ; ERANGE == 34: число не помещается в signed 64-bit.
    call __errno_location
    cmp  dword [rax], 34
    je   .parse_error

    mov  rbx, [rbp - 48]             ; конец разобранного числа
    cmp  rbx, r12
    je   .parse_error               ; strtoll не прочитал ни одной цифры

    ; Проверяем переполнение суммы строки.
    add  qword [r13], r15
    jo   .parse_error

    inc  qword [r14]
    jo   .parse_error

    mov  r12, rbx

    ; Пропускаем пробелы после числа.
.skip_after_number:
    mov  al, [r12]
    cmp  al, ' '
    je   .after_number_advance
    cmp  al, 9
    je   .after_number_advance
    cmp  al, 13
    je   .after_number_advance
    cmp  al, 10
    je   .after_number_advance
    jmp  .check_separator

.after_number_advance:
    inc  r12
    jmp  .skip_after_number

.check_separator:
    cmp  byte [r12], 0
    je   .parse_success             ; строка закончилась после числа

    cmp  byte [r12], ','
    jne  .parse_error               ; ожидалась запятая или конец строки
    inc  r12

    ; После запятой пропускаем пробелы, но требуем ещё одно число.
.skip_after_comma:
    mov  al, [r12]
    cmp  al, ' '
    je   .comma_advance
    cmp  al, 9
    je   .comma_advance
    cmp  al, 13
    je   .comma_advance
    cmp  al, 10
    je   .comma_advance
    jmp  .check_value_after_comma

.comma_advance:
    inc  r12
    jmp  .skip_after_comma

.check_value_after_comma:
    cmp  byte [r12], 0
    je   .parse_error               ; запятая в конце строки
    jmp  .parse_number

.parse_success:
    mov  eax, 0
    jmp  .parse_return

.parse_error:
    mov  eax, 1

.parse_return:
    add  rsp, 8
    pop  r15
    pop  r14
    pop  r13
    pop  r12
    pop  rbx
    pop  rbp
    ret


section .note.GNU-stack noalloc noexec nowrite progbits
