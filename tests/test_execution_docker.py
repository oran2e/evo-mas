"""显式开启的真实 Docker 验收；默认不调用 Docker，也不读取 .env。

仅读取 EVO_DOCKER_TEST / IMAGE / BINARY / ENDPOINT 四个专用环境变量。
开启者须信任指定的本机 Docker CLI、daemon 和已在本地准备的 digest 镜像；
镜像须为 Linux，提供 /bin/sh、id、cat、sleep、支持 -o 的 /sbin/ip，且不能声明 VOLUME。
不启动 daemon、不拉取镜像、不执行来自环境变量的 shell 片段。

网络检查仅观察容器网络命名空间内的接口和路由，不等价于逃逸安全，
也不证明恶意镜像、宿主进程、内核或 daemon 安全。只读检查不声称
/proc、/dev 等特殊挂载全部只读；输出上限仅指执行器返回的合并输出。
"""
from __future__ import annotations

import ipaddress
import os
import re
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

import pytest
from mas.approval import ExecutionRequest, HostApprovals, ResourceLimits
from mas.execution import DockerExecutor, ExecutionResult

pytestmark = pytest.mark.skipif(
    os.environ.get("EVO_DOCKER_TEST") != "1",
    reason="真实 Docker 测试须显式设置 EVO_DOCKER_TEST=1 及三个后端配置变量",
)

_SHELL_PREFIX = "set -eu\nPATH=/usr/bin:/bin\nexport PATH\n"


@dataclass
class DockerRuntime:
    approvals: HostApprovals
    executor: DockerExecutor
    image: str
    root: Path
    config: Path
    base: list[str]
    name: str

    def cli(self, *args: str) -> bytes:
        # 仅用于固定的元数据查询；不经 shell，不继承宿主 Docker 配置或环境。
        try:
            result = subprocess.run(
                [*self.base, *args], timeout=15, stdin=subprocess.DEVNULL,
                capture_output=True,
                cwd=self.root, env={"PATH": "/usr/bin:/bin", "HOME": str(self.config),
                                    "LANG": "C"},
                shell=False, close_fds=True, check=False,
            )
        except (OSError, subprocess.TimeoutExpired):
            pytest.fail("显式开启后 Docker 查询不可用或超时", pytrace=False)
        if result.returncode != 0:
            # 不输出 daemon 的原始诊断，避免夹带宿主配置等不必要的信息。
            pytest.fail("显式开启后 Docker 查询失败；请检查本地 daemon、权限和镜像",
                        pytrace=False)
        return result.stdout

    def assert_removed(self) -> None:
        # 查询必须成功；不能将 inspect 报错（可能是 daemon 离线）当成删除成功。
        names = self.cli("container", "ls", "--all", "--filter",
                         f"name=^/{self.name}$", "--format", "{{.Names}}")
        assert names.strip() == b"", f"本次测试容器仍然存在：{self.name}"

    def run(self, script: str, *, limits: ResourceLimits | None = None) -> ExecutionResult:
        request = ExecutionRequest(
            "docker-integration", self.name, ("/bin/sh", "-c", _SHELL_PREFIX + script),
            self.image, self.root, ("input.txt",), limits=limits or ResourceLimits(),
        )
        # 宿主明确审批固定测试脚本及唯一输入；没有绕过审批或宿主执行回退。
        ticket = self.approvals.approve(request)
        try:
            return self.executor.execute(request, ticket)
        finally:
            self.assert_removed()


@pytest.fixture
def docker_runtime(monkeypatch):
    settings = {
        name: os.environ.get(name)
        for name in ("EVO_DOCKER_IMAGE", "EVO_DOCKER_BINARY", "EVO_DOCKER_ENDPOINT")
    }
    missing = [name for name, value in settings.items() if not value]
    if missing:
        pytest.fail("显式开启后缺少配置：" + ", ".join(missing), pytrace=False)
    image = settings["EVO_DOCKER_IMAGE"]
    binary = settings["EVO_DOCKER_BINARY"]
    endpoint = settings["EVO_DOCKER_ENDPOINT"]
    if (len(image) > 512
            or not re.fullmatch(r"[a-z0-9][a-z0-9./:_-]*@sha256:[0-9a-f]{64}", image)):
        pytest.fail("EVO_DOCKER_IMAGE 必须是 repo@sha256:<64位小写十六进制 digest>",
                    pytrace=False)
    if ("\x00" in binary or not Path(binary).is_absolute()
            or not Path(binary).is_file() or not os.access(binary, os.X_OK)):
        pytest.fail("EVO_DOCKER_BINARY 必须指向可信、可执行的 Docker CLI 绝对路径",
                    pytrace=False)
    approvals = HostApprovals()
    try:
        executor = DockerExecutor(approvals, docker_binary=binary, endpoint=endpoint)
    except ValueError:
        pytest.fail("EVO_DOCKER_ENDPOINT 必须是无路径穿越的本机 unix:/// socket",
                    pytrace=False)

    # 只固定本次容器名以独立查询删除结果；不 mock subprocess 或任何 Docker 行为。
    identity = uuid4()
    monkeypatch.setattr("mas.execution.uuid4", lambda: identity)
    with tempfile.TemporaryDirectory(prefix="evo-docker-test-", dir="/tmp") as temporary:
        private = Path(temporary).resolve(strict=True)  # macOS /var、/tmp 可能是软链。
        root = private / "source"
        root.mkdir()
        (root / "input.txt").write_bytes(b"approved input\n")
        (root / "undeclared.txt").write_bytes(b"not approved\n")
        (root / "undeclared-dir").mkdir()
        (root / "undeclared-dir" / "hidden.txt").write_bytes(b"not approved either\n")
        config = private / "docker-config"
        config.mkdir(mode=0o700)
        runtime = DockerRuntime(
            approvals, executor, image, root.resolve(strict=True), config,
            [binary, "--config", str(config), "--host", endpoint], "mas-" + identity.hex,
        )
        assert runtime.cli("version", "--format", "{{.Server.Os}}").strip() == b"linux"
        # inspect 不会拉取镜像；镜像缺失和不兼容必须失败，不能 skip。
        assert runtime.cli("image", "inspect", "--format", "{{len .Config.Volumes}}",
                           image).strip() == b"0", "镜像不能声明 VOLUME"
        runtime.assert_removed()
        yield runtime


def test_nonroot_readonly_and_declared_inputs(docker_runtime):
    result = docker_runtime.run(r"""
id -u
id -g
cat /work/input.txt
[ ! -e /work/undeclared.txt ]
[ ! -e /work/undeclared-dir ]
# 同时检查完整目录条目，而不只检查一个未声明文件名。
for entry in /work/* /work/.[!.]* /work/..?*; do
    if [ -e "$entry" ] || [ -L "$entry" ]; then
        [ "$entry" = /work/input.txt ]
    fi
done
# 写入失败本身也可能只是 DAC 权限限制；下方还必须审查真实挂载 ro 标志。
if (printf forbidden > /evo-readonly-probe) 2>/dev/null; then exit 21; fi
if (printf forbidden > /work/new-file) 2>/dev/null; then exit 22; fi
if (printf forbidden >> /work/input.txt) 2>/dev/null; then exit 23; fi
cat /proc/self/mountinfo
""")
    assert (result.stop_reason, result.returncode) == ("exited", 0)
    lines = result.output.decode("utf-8").splitlines()
    assert lines[:3] == ["65534", "65534", "approved input"]
    mounts = {}
    for line in lines[3:]:
        before, after = line.split(" - ", 1)
        fields = before.split()
        mounts[fields[4]] = (set(fields[5].split(",")), after.split()[0])
    for mountpoint in ("/", "/work"):
        assert mountpoint in mounts
        assert "ro" in mounts[mountpoint][0], f"{mountpoint} 必须是真实只读挂载"
    # /work 不能用额外子挂载绕过输入白名单。
    assert not any(path.startswith("/work/") for path in mounts)


# 精确名称与链路类型双重白名单；不因接口 DOWN 就允许 eth0/veth 等。
# gretap/erspan 的内核 fallback 本来就是 link/ether，不能按 ether 整类放行。
_FALLBACK_LINK_TYPES = {
    "tunl0": "ipip", "gre0": "gre", "gretap0": "ether", "erspan0": "ether",
    "ip_vti0": "ipip", "ip6_vti0": "tunnel6", "sit0": "sit",
    "ip6tnl0": "tunnel6", "ip6gre0": "[823]",
}
_NETWORK_PROBE = r"""
printf 'LINK\n'
/sbin/ip -o link show
printf 'ADDR4\n'
/sbin/ip -o -4 address show
printf 'ADDR6\n'
/sbin/ip -o -6 address show
printf 'ROUTE4\n'
/sbin/ip -o -4 route show table all
printf 'ROUTE6\n'
/sbin/ip -o -6 route show table all
printf 'END\n'
"""


def _assert_isolated_network(output: bytes) -> str:
    """解析固定探针；不调用 Docker，不回显环境或未验证的原始输出。"""
    try:
        text = output.decode("ascii")
    except UnicodeDecodeError:
        raise AssertionError("网络探针输出不是 ASCII") from None
    match = re.fullmatch(
        r"LINK\n(.*?)ADDR4\n(.*?)ADDR6\n(.*?)ROUTE4\n(.*?)ROUTE6\n(.*?)END\n",
        text, re.DOTALL,
    )
    assert match, "网络探针输出缺失、截断或分段异常"
    links, addr4, addr6, route4, route6 = match.groups()
    interfaces = {}
    indices = set()
    for row in links.splitlines():
        link = re.fullmatch(
            r"(\d+): ([a-zA-Z0-9_.-]+)(?:@NONE)?: <([^>]*)> .*?"
            r"\bstate (\w+) .*?\blink/(\S+) .*", row,
        )
        assert link, "无法解析接口信息"
        index, name, flags_text, state, kind = link.groups()
        assert name not in interfaces and index not in indices, "接口名称或索引重复"
        flags = set(flags_text.split(","))
        if name == "lo":
            assert kind == "loopback" and "LOOPBACK" in flags, "lo 必须是回环接口"
        else:
            assert name in _FALLBACK_LINK_TYPES, "发现非白名单外部接口（即使 DOWN 也拒绝）"
            assert kind == _FALLBACK_LINK_TYPES[name], "fallback 隧道链路类型不符"
            assert not flags & {"UP", "LOWER_UP", "RUNNING"}, "fallback 隧道不能为 UP"
            assert state == "DOWN", "fallback 隧道状态必须为 DOWN"
        interfaces[name] = index
        indices.add(index)
    assert "lo" in interfaces, "缺少 lo 回环接口"

    for version, addresses, routes in ((4, addr4, route4), (6, addr6, route6)):
        loopback = ipaddress.ip_network("127.0.0.0/8" if version == 4 else "::1/128")
        family = "inet" if version == 4 else "inet6"
        for row in addresses.splitlines():
            address = re.fullmatch(r"(\d+): (\S+)\s+(inet6?) (\S+) .+", row)
            assert address, "无法解析接口地址"
            index, name, actual_family, cidr = address.groups()
            assert name == "lo", "非 lo 接口不能配置 IPv4/IPv6 地址"
            assert index == interfaces[name] and actual_family == family, "地址接口或协议不符"
            try:
                parsed = ipaddress.ip_interface(cidr)
            except ValueError:
                raise AssertionError("无法解析 IP 地址") from None
            assert parsed.version == version and parsed.network.subnet_of(loopback), (
                "lo 地址必须限定在回环地址范围"
            )
        for row in routes.splitlines():
            fields = row.split()
            assert len(fields) >= 4, "无法解析路由"
            # 查询 table all，覆盖 local/main 之外的路由表；不只排除 default。
            assert fields[0] in {"local", "broadcast"}, "不允许非回环本地路由"
            assert fields.count("dev") == 1 and fields.index("dev") + 1 < len(fields), (
                "路由必须有唯一输出接口"
            )
            assert fields[fields.index("dev") + 1] == "lo", "不允许通过外部接口的路由"
            assert not {"via", "nexthop", "encap"} & set(fields), "不允许网关或转发路由"
            try:
                destination = ipaddress.ip_network(fields[1], strict=False)
            except ValueError:
                raise AssertionError("无法解析路由目的地址") from None
            assert destination.version == version and destination.subnet_of(loopback), (
                "路由目的地址必须限定在回环地址范围"
            )
    fallback = ", ".join(sorted(set(interfaces) - {"lo"})) or "无"
    return (f"lo 存在；允许的 fallback 隧道均 DOWN 且无 IPv4/IPv6 地址：{fallback}；"
            "全部 IPv4/IPv6 路由表未见外部路由")


def test_no_external_network_interfaces_or_routes(docker_runtime):
    result = docker_runtime.run(_NETWORK_PROBE)
    assert (result.stop_reason, result.returncode) == ("exited", 0), "网络探针执行失败"
    print(_assert_isolated_network(result.output))


def test_output_cap_and_container_removal(docker_runtime):
    # 有限输出明显超过上限；不用无限循环或依赖镜像额外的 yes/head 工具。
    result = docker_runtime.run(r"""
i=0
while [ "$i" -lt 8192 ]; do
    printf x
    i=$((i + 1))
done
""", limits=ResourceLimits(timeout_seconds=30, output_bytes=1024))
    assert result.stop_reason == "output_limit"
    assert result.returncode == -1
    assert result.output == b"x" * 1024


def test_timeout_destroys_started_container(docker_runtime):
    result = docker_runtime.run(r"""
printf 'container-started\n'
exec sleep 60
""", limits=ResourceLimits(timeout_seconds=10, output_bytes=1024))
    assert result.stop_reason == "timeout"
    assert result.returncode == -1
    # 必须证实容器实际执行过脚本，不能将启动失败或客户端挂起误认成验收成功。
    assert result.output == b"container-started\n"
    # run() 的 finally 已通过成功的 daemon 查询确认该唯一容器不再存在（含停止态）。
