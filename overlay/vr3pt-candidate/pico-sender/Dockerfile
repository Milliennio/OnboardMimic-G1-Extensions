FROM onboardmimic-pico-receiver:yzp-controller-clock
COPY patch_receiver.py /app/
RUN python3 /app/patch_receiver.py /opt/sdk-src/bindings/py_bindings.cpp \
 && CMAKE_GENERATOR="Unix Makefiles" python3 -m pip install --no-cache-dir --force-reinstall /opt/sdk-src \
 && python3 -c 'from xrobotoolkit_sdk import _core as c; assert all(read()[0] == 0 and read()[2] is None for read in (c.get_left_tracking_sample,c.get_right_tracking_sample,c.get_head_tracking_sample))'
