# OnboardMimic G1 Extensions

2026-12-20 双 Dex3 机载版源码补丁。基线为 [LambdaHumanoid/OnboardMimic v0.2.0](https://github.com/LambdaHumanoid/OnboardMimic/tree/282bd26bfbb8926e8cd0ac6c5f7a7381445e4b11)。这是定制版本，源码变更见 g1.patch。保留上游 LICENSE 和署名。模型及其他第三方组件需另按各自许可获取。

## 在第二台 G1 上准备独立副本

从两个仓库的共同父目录执行。将示例地址替换为第二台 G1 的 wlan0 地址及配对头显地址。若已经有该提交的 Git 仓库，直接使用其路径，跳过第一条。不要在现有运行目录直接覆盖文件。

~~~bash
git clone --depth 1 --branch v0.2.0 https://github.com/LambdaHumanoid/OnboardMimic.git om-base
git clone https://github.com/Milliennio/OnboardMimic-G1-Extensions.git
cd OnboardMimic-G1-Extensions
python3 stage.py ../om-base ../g1-staged --g1 192.0.2.10 --pico 192.0.2.11
~~~

离线 ZIP 解压后可跳过第二条。stage.py 要求全新输出目录，克隆本地基线，执行 git apply --check 和应用，校验 27 个文件、检查 Python 语法并模拟双手操作。不会安装服务、启动机器人或修改现有 checkout。输出的 vr3pt-retest 是定制源码，其他目录是机载配套文件。原机独立 native-src 对应官方 onboardmimic/backends/sonic/deploy 下的 C++ 源码。上游发布清单仍描述原版，不能用其证明定制二进制有效。

## 从源码到运行环境

1. 原机为 Orin NX、L4T R35.3.1、29 关节 G1 EDU。先对照目标机。运行模板约定根目录 /home/unitree/yzp/onboardmimic，基础安装放在该目录的 OnboardMimic 下，保留其 .venv、原生桥、PICO devices.json。检查 project-env.sh 内 ROS 路径、eth0 和 wlan0。两机本体 DDS 必须隔离，避免共同接收运动命令。
2. 在独立副本准备官方 SONIC 的 thirdparty、ONNX 权重、运行库、TensorRT 和 ONNX Runtime。按目标板生成引擎。执行 bash build.sh ../g1-staged，必要时追加 -Donnxruntime_INCLUDE_DIR=实际目录 -Donnxruntime_LIBRARY=实际库文件。脚本只编译持物控制器及只读遥控采集。源机已部署双手二进制 SHA256 为 6af076d619bd47bc291a4ddb63488d220d9c4c33f2810ab990a8abc7665e6350，跨机器重新编译不要求字节一致。
3. PICO 依赖在 staging 根目录执行以下命令准备，需 ARM64 Docker 环境。若已有对应镜像请先核对版本，避免覆盖。

~~~bash
python3 pico-build/fetch_dependencies.py
docker build -t onboardmimic-pico-receiver:yzp-v0.2.0 pico-build
docker build -f pico-build/Dockerfile.controller-clock -t onboardmimic-pico-receiver:yzp-controller-clock pico-build
docker build -t onboardmimic-pico-receiver:yzp-vr3pt-tracking vr3pt-candidate/pico-sender
~~~

4. 手工核对后才将配套文件合入目标根目录。先备份同名文件，检查 systemd 服务命名冲突、ROS、GStreamer、TeleImager 55555、SDK 和 8769 等端口。按目标机原安装配置创建独立 config/planner-service-preview/http.token（权限 0600），不要复制源机 token。请先核实 start-standby.sh 中所有绝对路径，脚本只供具备相同目录布局的机器。不要在 staging 目录直接运行启动脚本。回退时停止定制服务，恢复目标机原有目录及服务配置。
5. 不包含原机凭据、序列号配置、运行时日志、二进制、缓存、镜像、遥控使能文件。第二台实机尚未验收。先验证无运动待机，检查各控制源归属，之后可靠支撑下逐项空载验收。

## 功能与已知限制

- 网页 Planner、PICO Pose、VR3PT，双臂保持、负载预补偿、Pose 过渡与朝向处理。PICO 全身断流会请求普通 Planner，不保证自动保持双臂。
- 左手 X 夹取、长按 Y 张开，右手 A 夹取、长按 B 张开。关闭 XRoboToolkit 的 Switch w/ A Button。双手命令确认不能证明物体夹稳。刚部署的右手未完成实物抓取验收。
- XRoboToolkit Remote Vision 选 ZEDMINI，命令端口 13579。遥控平移 0 至 0.5 m/s，保留源机回退后的积分转向。原机曾发生持续旋转、超速停机和高温故障，原因尚未完全确认。遥控输出默认不启用，自动收身未开启。
- 仅验证源码重建及隔离测试，不保证第二台设备的构建、平衡、无线断连或带载安全。
