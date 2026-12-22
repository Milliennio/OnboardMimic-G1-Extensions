"""Add atomic per-controller pose/timestamp reads to the pinned SDK."""
from pathlib import Path
import sys

path = Path(sys.argv[1])
source = path.read_text()

def replace(old, new):
    global source
    if source.count(old) != 1:
        raise ValueError("Unexpected pinned SDK layout: " + old)
    source = source.replace(old, new)

for side in ("Left", "Right"):
    pose = side + "ControllerPose"
    timestamp = side + "ControllerTimestampNs"
    lower = side.lower()
    replace(f"std::array<double, 7> {pose};",
            f"std::array<double, 7> {pose};\nint64_t {timestamp} = 0;")
    replace(f'{pose} = stringToPoseArray({lower}["pose"].get<std::string>());',
            f'const auto poseSample = stringToPoseArray({lower}["pose"].get<std::string>());\n'
            f'                        const auto poseStamp = value.value("timeStampNs", int64_t{{0}});\n'
            f'                        {pose} = poseSample;\n'
            f'                        {timestamp} = poseStamp;')
    getter = f"get{side}ControllerSample"
    replace(f"std::array<double, 7> get{side}ControllerPose() {{",
            f"std::pair<int64_t, std::array<double, 7>> {getter}() {{\n"
            f"    std::lock_guard<std::mutex> lock({lower}Mutex);\n"
            f"    return {{{timestamp}, {pose}}};\n"
            f"}}\n\nstd::array<double, 7> get{side}ControllerPose() {{")
    replace(f'    XRT_FUNCTION("get_{lower}_controller_pose",',
            f'    XRT_FUNCTION("get_{lower}_controller_sample", {getter}, "tuple", "Timestamp and pose under one lock."),\n'
            f'    XRT_FUNCTION("get_{lower}_controller_pose",')

# Explicit Python conversion keeps the frame stamp an integer.
replace("PyMethodDef kMethods[] = {", """template <typename Getter>
PyObject* ControllerSampleToPython(Getter getter) {
    const auto sample = getter();
    PyObject* pose = PyList_New(7);
    if (!pose) return nullptr;
    for (int i = 0; i < 7; ++i) {
        PyObject* value = PyFloat_FromDouble(sample.second[i]);
        if (!value) { Py_DECREF(pose); return nullptr; }
        if (PyList_SetItem(pose, i, value) < 0) { Py_DECREF(pose); return nullptr; }
    }
    return Py_BuildValue("(LN)", static_cast<long long>(sample.first), pose);
}

PyObject* pyLeftControllerSample(PyObject*, PyObject*) {
    return ControllerSampleToPython(getLeftControllerSample);
}

PyObject* pyRightControllerSample(PyObject*, PyObject*) {
    return ControllerSampleToPython(getRightControllerSample);
}

PyMethodDef kMethods[] = {""")
for side in ("Left", "Right"):
    lower = side.lower()
    replace(f'    XRT_FUNCTION("get_{lower}_controller_sample", get{side}ControllerSample, "tuple", "Timestamp and pose under one lock."),',
            f'    {{"get_{lower}_controller_sample", py{side}ControllerSample, METH_NOARGS, "Timestamp and pose under one lock."}},')
path.write_text(source)
