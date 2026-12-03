#include <android/bitmap.h>
#include <jni.h>
#include "m10rPerspectiveWarp.hpp"

extern "C" JNIEXPORT jint JNICALL
Java_com_particlesdevs_photoncamera_m10r_M10RPerspectiveJpeg_00024Native_warp(
        JNIEnv* env, jclass, jobject src, jobject dst, jdoubleArray quad, jdoubleArray lens,
        jdoubleArray matrix, jintArray limits) {
    AndroidBitmapInfo s{}, d{};
    if (!src || !dst || !quad || !lens || !matrix || !limits || env->IsSameObject(src,dst) ||
            env->GetArrayLength(quad)!=8 || env->GetArrayLength(lens)!=10 ||
            env->GetArrayLength(matrix)!=6 || env->GetArrayLength(limits)!=4 ||
            AndroidBitmap_getInfo(env,src,&s) || AndroidBitmap_getInfo(env,dst,&d) ||
            s.format!=ANDROID_BITMAP_FORMAT_RGBA_8888 || d.format!=ANDROID_BITMAP_FORMAT_RGBA_8888)
        return 3;
    double corners[8], optical[10], affine[6];
    jint bounds[4];
    env->GetDoubleArrayRegion(quad,0,8,corners);
    env->GetDoubleArrayRegion(lens,0,10,optical);
    env->GetDoubleArrayRegion(matrix,0,6,affine);
    env->GetIntArrayRegion(limits,0,4,bounds);
    if (env->ExceptionCheck()) return 3;
    void* input=nullptr;
    void* output=nullptr;
    if (AndroidBitmap_lockPixels(env,src,&input)!=ANDROID_BITMAP_RESULT_SUCCESS) return 3;
    int result=3;
    if (AndroidBitmap_lockPixels(env,dst,&output)==ANDROID_BITMAP_RESULT_SUCCESS) {
        result=m10r_perspective::warp(
                {static_cast<uint8_t*>(input),int(s.width),int(s.height),int(s.stride)},
                {static_cast<uint8_t*>(output),int(d.width),int(d.height),int(d.stride)},
                corners,optical,affine,bounds);
        AndroidBitmap_unlockPixels(env,dst);
    }
    AndroidBitmap_unlockPixels(env,src);
    return result;
}
