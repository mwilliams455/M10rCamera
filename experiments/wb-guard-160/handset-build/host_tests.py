"""Build the host JNI libraries used by the M10rCamera JVM tests (Linux x86-64)."""
import argparse
import concurrent.futures
import os
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("app", type=Path)
    parser.add_argument("bitmap_stub", type=Path, help="Directory containing Android bitmap header from DETAIL4A verification")
    parser.add_argument("--jdk", type=Path, default=os.environ.get("JAVA_HOME"))
    options = parser.parse_args()
    if not options.jdk:
        parser.error("Set JAVA_HOME or provide --jdk")
    app = options.app.resolve()
    cpp = app / "app/src/main/cpp"
    dest = app.parent / "verification/shadow-build"
    dest.mkdir(parents=True, exist_ok=True)
    common = ["g++", "-shared", "-fPIC", "-O3", "-std=c++17", "-pthread",
              "-ffp-contract=off", "-fno-fast-math", "-Wl,-z,defs",
              "-I" + str(options.jdk / "include"), "-I" + str(options.jdk / "include/linux"),
              "-I" + str(options.bitmap_stub.resolve()), "-I" + str(cpp)]
    builds = {
        "dngCreator": ([], ["m10rRender.cpp", "m10rExposure1B.cpp"]),
        "m10rcolour3h": ([], ["m10rColour3H.cpp"]),
        "m10rcolour3i": ([], ["m10rColour3I.cpp"]),
        "m10rtungsten3j": ([], ["m10rTungsten3J.cpp"]),
        "m10rexposureprep": ([], ["m10rExposurePrep1E.cpp"]),
        "m10rfirmwareshadow": ([], sorted(str(p.relative_to(cpp)) for p in (cpp / "mfmshadow2r").glob("*.cpp"))),
        "m10rsaturation159": (["-DM10R_SATURATION_TILES_ONLY"],
                             ["m10rRender.cpp", "m10rColour3H.cpp", "m10rColour3I.cpp"]),
        "m10ramaze": (["-I" + str(cpp / "amaze1a/upstream/include")],
                     ["amaze1a/jni.cpp", "amaze1a/upstream/amaze_m10r_fix1.cc", "amaze1a/upstream/border.cc"]),
    }
    def compile_lib(name):
        flags, sources = builds[name]
        subprocess.run(common + flags + [cpp / s for s in sources] +
                       ["-o", dest / ("lib" + name + ".so")], check=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(compile_lib, builds))
    print("Built", len(builds), "host JNI libraries")


if __name__ == "__main__":
    main()
