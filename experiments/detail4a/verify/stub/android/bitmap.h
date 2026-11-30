// Host stub of the NDK bitmap API: one global RGBA_8888 buffer stands in for the Bitmap.
#pragma once
#include <jni.h>
#include <cstdint>
enum { ANDROID_BITMAP_RESULT_SUCCESS = 0 };
enum { ANDROID_BITMAP_FORMAT_RGBA_8888 = 1 };
struct AndroidBitmapInfo { uint32_t width, height, stride; int32_t format; uint32_t flags; };
struct HostBitmap { uint8_t* pixels; uint32_t width, height, stride; };
inline int AndroidBitmap_getInfo(JNIEnv*, jobject b, AndroidBitmapInfo* i) {
    auto* hb = reinterpret_cast<HostBitmap*>(b); i->width = hb->width; i->height = hb->height;
    i->stride = hb->stride; i->format = ANDROID_BITMAP_FORMAT_RGBA_8888; i->flags = 0; return 0; }
inline int AndroidBitmap_lockPixels(JNIEnv*, jobject b, void** p) { *p = reinterpret_cast<HostBitmap*>(b)->pixels; return 0; }
inline int AndroidBitmap_unlockPixels(JNIEnv*, jobject) { return 0; }
