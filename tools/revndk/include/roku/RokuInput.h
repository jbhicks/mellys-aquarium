/*
 * roku/RokuInput.h - clean-room reconstruction of the IDK native input API
 *
 * (Header name and include path restored from public sample code, which
 * writes `#include <roku/RokuInput.h>`; the original file itself was never
 * seen by us and is not reproduced here.)
 *
 * The Roku Independent Developer Kit (2021-2023) shipped one Roku-written
 * native library, libRokuNDK.so. Its complete surface, as used by every
 * sample binary we have analysed (tools/revndk/api_inventory.md), is the
 * seven functions below. This header restates that surface from:
 *
 *   - the ELF dynamic symbol table of idk_ShaderDemo (7 undefined symbols
 *     RokuInputContext_create/_hasEvents/_getEvent/_release and
 *     RokuInputEvent_getType/_getButton/_release);
 *   - public sample code that links against the originals
 *     (cdoty/SuperPlayExtended, MIT, Src/Roku/SystemWindow.cpp), which
 *     shows call order, argument shapes and return conventions;
 *   - enum constant names visible in that same public sample.
 *
 * No Roku header file was copied into this reconstruction. Enum values are
 * OUR placeholders, ordered as they appear in the sample's switch labels -
 * they matter only if you also build against real firmware libraries,
 * which you cannot (the NDK libs left the device with OS 12.5). On a
 * modern stick this API exists nowhere: it documents what the platform
 * *did* expose. Types/signatures not directly observable are marked
 * inferred.
 */
#ifndef ROKU_INPUT_H_RECON
#define ROKU_INPUT_H_RECON

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef struct RokuInputContext RokuInputContext;   /* opaque */
typedef struct RokuInputEvent RokuInputEvent;       /* opaque */

/* Event type tags passed to RokuInputEvent_getType().
 * Names from public sample code; values are our placeholders (inferred). */
enum RokuInputEventType {
    ROKU_INPUT_EVENT_TYPE_FIRST = 0,
    ROKU_INPUT_EVENT_TYPE_BUTTON_PRESSED,
    ROKU_INPUT_EVENT_TYPE_BUTTON_RELEASED,
    ROKU_INPUT_EVENT_TYPE_POINTER,        /* seen, never observed firing */
    ROKU_INPUT_EVENT_TYPE_MOTION,         /* seen, never observed firing */
    ROKU_INPUT_EVENT_TYPE_KEY_PRESSED,    /* seen, never observed firing */
    ROKU_INPUT_EVENT_TYPE_KEY_RELEASED    /* seen, never observed firing */
};

/* Remote buttons passed to RokuInputEvent_getButton(). Names from public
 * sample code; values are our placeholders (inferred). The A/B/Select/
 * Start aliases say what it is: this is the consumer-remote event stream
 * (CEC-style), so IR/RF sticks and BLE remotes both land here. */
enum RokuInputButton {
    ROKU_INPUT_BUTTON_FIRST = 0,
    ROKU_INPUT_BUTTON_UP,
    ROKU_INPUT_BUTTON_DOWN,
    ROKU_INPUT_BUTTON_LEFT,
    ROKU_INPUT_BUTTON_RIGHT,
    ROKU_INPUT_BUTTON_OK,
    ROKU_INPUT_BUTTON_BACK,
    ROKU_INPUT_BUTTON_HOME,
    ROKU_INPUT_BUTTON_REWIND,     /* ROKU_INPUT_BUTTON_RWD */
    ROKU_INPUT_BUTTON_PLAYPAUSE,  /* ROKU_INPUT_BUTTON_PLAY */
    ROKU_INPUT_BUTTON_FASTFORWARD,/* ROKU_INPUT_BUTTON_FWD */
    ROKU_INPUT_BUTTON_A,
    ROKU_INPUT_BUTTON_B,
    ROKU_INPUT_BUTTON_SELECT,
    ROKU_INPUT_BUTTON_START
};

/* Create the process input context; the OS routes the active-app's remote
 * events to it. Returns 0 on success, nonzero on failure (observed: public
 * sample compares against 0). */
int32_t RokuInputContext_create(RokuInputContext **ppContext);

/* 1 if at least one queued event (sample compares == 1), else 0. */
int32_t RokuInputContext_hasEvents(RokuInputContext *pContext);

/* Pop one event: writes an owned RokuInputEvent* into *ppEvent and returns
 * 1; returns 0 when the queue drains. Caller must RokuInputEvent_release(). */
int32_t RokuInputContext_getEvent(RokuInputContext *pContext,
                                  RokuInputEvent **ppEvent);

/* Drop the context (after all events released). */
void RokuInputContext_release(RokuInputContext *pContext);

/* enum RokuInputEventType (returned as int32_t). */
int32_t RokuInputEvent_getType(RokuInputEvent *pEvent);

/* enum RokuInputButton (returned as int32_t). */
int32_t RokuInputEvent_getButton(RokuInputEvent *pEvent);

/* Free one popped event. */
void RokuInputEvent_release(RokuInputEvent *pEvent);

/* Not in the analysed binaries, but implied by POINTER/KEY event types:
 * RokuInputEvent_getPointerX/_getPointerY/_getKey almost certainly exist
 * with obvious signatures (all inferred, zero observations). */

#ifdef __cplusplus
}
#endif

#endif /* ROKU_INPUT_H_RECON */
