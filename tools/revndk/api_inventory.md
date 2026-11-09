Recovered 2026-11-08 by `tools/revndk/elf_api.py` from the ELF binary inside
`idk_ShaderDemo_1.squashfs.bin` (Matt-Moores/Roku_IDK_shaders, unchanged
across all three sample builds). Symbol names only - facts, not code. The
three IDK demos share one identical binary (161,828-byte ARM ELF32,
ET_EXEC, interpreter `/lib/ld-linux.so.3`).

Full DT_NEEDED list of a Roku native app: `libc.so.6 libpthread.so.0
librt.so.1 libdl.so.2 libstdc++.so.6 libEGL.so libGLESv2.so libz.so.1
libRokuNDK.so libgcc_s.so.1`. The only Roku-written symbols are the seven
`RokuInput*` calls below - graphics come from stock EGL/GLESv2. Caveat,
added after the fact: this inventory is the **graphics-sample** surface.
The IDK tarball also shipped `sfx` (PCM sound effects), `video` and
`video-drm` samples, so the complete native surface included Roku audio
and video APIs beyond these seven functions (documented in the tarball's
own docs, which are gone; the demo corpus here did not contain them).

---

elf_000000.bin - native API surface recovered by tools/revndk/elf_api.py

## libRokuNDK.so (7)
    RokuInputContext_create
    RokuInputContext_getEvent
    RokuInputContext_hasEvents
    RokuInputContext_release
    RokuInputEvent_getButton
    RokuInputEvent_getType
    RokuInputEvent_release

## libEGL.so (10)
    eglChooseConfig
    eglCreateContext
    eglCreateWindowSurface
    eglDestroyContext
    eglDestroySurface
    eglGetDisplay
    eglInitialize
    eglMakeCurrent
    eglSwapBuffers
    eglTerminate

## libGLESv2.so (36)
    glAttachShader
    glBindAttribLocation
    glBindBuffer
    glBlendFunc
    glBufferData
    glClear
    glClearColor
    glClearDepthf
    glCompileShader
    glCreateProgram
    glCreateShader
    glCullFace
    glDeleteBuffers
    glDeleteProgram
    glDeleteShader
    glDepthFunc
    glDisable
    glDrawElements
    glEnable
    glEnableVertexAttribArray
    glFrontFace
    glGenBuffers
    glGetError
    glGetProgramInfoLog
    glGetProgramiv
    glGetShaderInfoLog
    glGetShaderiv
    glGetUniformLocation
    glLinkProgram
    glShaderSource
    glUniform1f
    glUniform1i
    glUniform2f
    glUniformMatrix4fv
    glUseProgram
    glVertexAttribPointer

## libstdc++.so.6 (48)
    _ZNKSt9type_infoeqERKS_
    _ZNSt11logic_errorC2ERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEE
    _ZNSt11logic_errorC2ERKS_
    _ZNSt12future_errorD1Ev
    _ZNSt13__future_base12_Result_baseC2Ev
    _ZNSt13__future_base12_Result_baseD2Ev
    _ZNSt13__future_base13_State_baseV211_Make_ready6_M_setEv
    _ZNSt15__exception_ptr13exception_ptr4swapERS0_
    _ZNSt15__exception_ptr13exception_ptrC1EPv
    _ZNSt15__exception_ptr13exception_ptrD1Ev
    _ZNSt18condition_variable10notify_allEv
    _ZNSt18condition_variable10notify_oneEv
    _ZNSt18condition_variable4waitERSt11unique_lockISt5mutexE
    _ZNSt18condition_variableC1Ev
    _ZNSt18condition_variableD1Ev
    _ZNSt28__atomic_futex_unsigned_base17_M_futex_wait_forEPjjbRKNSt6chrono8durationIxSt5ratioILx1ELx1000000000EEEE
    _ZNSt28__atomic_futex_unsigned_base19_M_futex_notify_allEPj
    _ZNSt6chrono3_V212steady_clock3nowEv
    _ZNSt6thread15_M_start_threadESt10unique_ptrINS_6_StateESt14default_deleteIS1_EEPFvvE
    _ZNSt6thread4joinEv
    _ZNSt6thread6_StateD2Ev
    _ZNSt6thread6detachEv
    _ZNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEE6insertEjPKc
    _ZNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEC1EOS4_
    _ZNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEED1Ev
    _ZNSt8ios_base4InitC1Ev
    _ZNSt8ios_base4InitD1Ev
    _ZSt11__once_call
    _ZSt15__once_callable
    _ZSt15future_categoryv
    _ZSt17__throw_bad_allocv
    _ZSt17current_exceptionv
    _ZSt20__throw_future_errori
    _ZSt20__throw_length_errorPKc
    _ZSt20__throw_system_errori
    _ZSt25__throw_bad_function_callv
    _ZSt9terminatev
    _ZTIN10__cxxabiv115__forced_unwindE
    _ZdlPvj
    _Znwj
    __cxa_allocate_exception
    __cxa_begin_catch
    __cxa_end_catch
    __cxa_end_cleanup
    __cxa_init_primary_exception
    __cxa_pure_virtual
    __cxa_rethrow
    __gxx_personality_v0

## libc.so.6 (+ pthread/rt/dl) (28)
    __aeabi_atexit
    __aeabi_unwind_cpp_pr0
    __aeabi_unwind_cpp_pr1
    __assert_fail
    __errno_location
    __gmon_start__
    __libc_start_main
    __once_proxy
    __pthread_key_create
    abort
    close
    fflush
    fprintf
    free
    fwrite
    lseek
    malloc
    memcpy
    memmove
    memset
    mmap
    munmap
    nanosleep
    open
    raise
    sigaction
    sigemptyset
    strerror

## other / crt (6)
    _ITM_deregisterTMCloneTable
    _ITM_registerTMCloneTable
    pthread_create
    pthread_mutex_lock
    pthread_mutex_unlock
    pthread_once
