"""Add atomic stamp/pose/validity samples to the pinned controller-clock SDK."""
from pathlib import Path
import sys

path = Path(sys.argv[1])
source = path.read_text()

def replace(old, new):
    global source
    if source.count(old) != 1:
        raise ValueError('Unexpected SDK layout: ' + old)
    source = source.replace(old, new)

replace('int64_t HeadTimeStampNs = 0;', '''int64_t HeadTimeStampNs = 0;
int HeadTracking = -1, LeftTracking = -1, RightTracking = -1;

int readTracking(const nlohmann::json& sample) {
    const auto status = sample.find("omTracked");
    if (status == sample.end()) return -1;
    return status->is_boolean() && status->get<bool>() ? 1 : 0;
}''')
for role in ('Left', 'Right', 'Head'):
    key = role.lower() if role != 'Head' else 'headset'
    stamp = role+'ControllerTimestampNs' if role != 'Head' else 'HeadTimeStampNs'
    expr = 'poseStamp' if role != 'Head' else 'value.value("timeStampNs", int64_t{0})'
    call = f'{stamp} = {expr};'
    replace(call, call + f'\n                        {role}Tracking = readTracking({key});')

replace('PyMethodDef kMethods[] = {', '''// The pose and the validity flag belong to the same SDK sample.
PyObject* TrackingSampleToPython(std::mutex& lock, const int64_t& stamp,
        const std::array<double, 7>& angles, const int& tracked) {
    std::lock_guard<std::mutex> guard(lock);
    PyObject* pose = PyList_New(7);
    if (!pose) return nullptr;
    for (int i = 0; i < 7; ++i) {
        PyObject* value = PyFloat_FromDouble(angles[i]);
        if (!value) { Py_DECREF(pose); return nullptr; }
        if (PyList_SetItem(pose, i, value) < 0) { Py_DECREF(pose); return nullptr; }
    }
    PyObject* validity = tracked == -1 ? Py_None : tracked ? Py_True : Py_False;
    return Py_BuildValue("(LNO)", static_cast<long long>(stamp), pose, validity);
}
PyObject* pyLeftTracking(PyObject*, PyObject*) {
    return TrackingSampleToPython(leftMutex, LeftControllerTimestampNs, LeftControllerPose, LeftTracking);
}
PyObject* pyRightTracking(PyObject*, PyObject*) {
    return TrackingSampleToPython(rightMutex, RightControllerTimestampNs, RightControllerPose, RightTracking);
}
PyObject* pyHeadTracking(PyObject*, PyObject*) {
    return TrackingSampleToPython(headsetPoseMutex, HeadTimeStampNs, HeadsetPose, HeadTracking);
}
PyMethodDef kMethods[] = {
    {"get_left_tracking_sample", pyLeftTracking, METH_NOARGS, nullptr},
    {"get_right_tracking_sample", pyRightTracking, METH_NOARGS, nullptr},
    {"get_head_tracking_sample", pyHeadTracking, METH_NOARGS, nullptr},''')
path.write_text(source)
