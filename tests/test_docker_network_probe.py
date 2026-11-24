"""Parser-only regressions: no Docker, environment switches, or network; do not inherit integration-module skip markers."""
import pytest
from test_execution_docker import _assert_isolated_network


_LO = ("1: lo: <LOOPBACK,UP,LOWER_UP> mtu 65536 qdisc noqueue state UNKNOWN "
       "qlen 1000\\    link/loopback 00:00:00:00:00:00 brd 00:00:00:00:00:00\n")
_ADDR4 = ("1: lo    inet 127.0.0.1/8 scope host lo\\       "
          "valid_lft forever preferred_lft forever\n")
_ADDR6 = ("1: lo    inet6 ::1/128 scope host \\       "
          "valid_lft forever preferred_lft forever\n")
_ROUTE4 = ("local 127.0.0.0/8 dev lo table local scope host src 127.0.0.1\n"
           "local 127.0.0.1 dev lo table local scope host src 127.0.0.1\n"
           "broadcast 127.255.255.255 dev lo table local scope link src 127.0.0.1\n")
_ROUTE6 = "local ::1 dev lo table local metric 0\n"
# Independently list observed names/types so reusing the implementation allowlist cannot conceal accidental changes.
_FALLBACKS = [
    ("tunl0", "ipip"), ("gre0", "gre"), ("gretap0", "ether"), ("erspan0", "ether"),
    ("ip_vti0", "ipip"), ("ip6_vti0", "tunnel6"), ("sit0", "sit"),
    ("ip6tnl0", "tunnel6"), ("ip6gre0", "[823]"),
]


def _link(name="tunl0", kind="ipip", flags="NOARP", state="DOWN", index=2):
    return (f"{index}: {name}@NONE: <{flags}> mtu 1480 qdisc noop state {state} "
            f"qlen 1000\\    link/{kind} 0.0.0.0 brd 0.0.0.0\n")


def _probe(*, links=_LO, addr4=_ADDR4, addr6=_ADDR6, route4=_ROUTE4, route6=_ROUTE6):
    return (f"LINK\n{links}ADDR4\n{addr4}ADDR6\n{addr6}"
            f"ROUTE4\n{route4}ROUTE6\n{route6}END\n").encode("ascii")


def test_accept_loopback_only():
    assert "lo 存在" in _assert_isolated_network(_probe())


def test_accept_all_observed_down_fallbacks():
    links = _LO + "".join(_link(name, kind, index=index)
                          for index, (name, kind) in enumerate(_FALLBACKS, start=2))
    summary = _assert_isolated_network(_probe(links=links))
    assert "均 DOWN 且无 IPv4/IPv6 地址" in summary
    assert all(name in summary for name, _ in _FALLBACKS)


@pytest.mark.parametrize("name,kind", _FALLBACKS)
def test_reject_each_up_fallback_even_when_operstate_down(name, kind):
    with pytest.raises(AssertionError, match="不能为 UP"):
        _assert_isolated_network(_probe(links=_LO + _link(name, kind, flags="NOARP,UP")))


@pytest.mark.parametrize("flags,state", [
    ("NOARP,LOWER_UP", "DOWN"), ("NOARP,RUNNING", "DOWN"),
    ("NOARP", "UP"), ("NOARP", "UNKNOWN"), ("NOARP", "DORMANT"),
])
def test_reject_active_or_unknown_fallback(flags, state):
    with pytest.raises(AssertionError, match="不能为 UP|必须为 DOWN"):
        _assert_isolated_network(_probe(links=_LO + _link(flags=flags, state=state)))


@pytest.mark.parametrize("name,kind", [
    ("eth0", "ether"), ("veth0", "ether"), ("wlan0", "ether"),
    ("docker0", "ether"), ("dummy0", "ether"), ("tunl1", "ipip"),
    ("gre1", "gre"), ("eth0", "ipip"),
])
def test_reject_external_or_nonfallback_interface_even_down(name, kind):
    with pytest.raises(AssertionError, match="非白名单外部接口"):
        _assert_isolated_network(_probe(links=_LO + _link(name, kind)))


def test_reject_wrong_fallback_type():
    with pytest.raises(AssertionError, match="链路类型不符"):
        _assert_isolated_network(_probe(links=_LO + _link(kind="ether")))


@pytest.mark.parametrize("version,cidr", [(4, "192.0.2.1/24"), (6, "fe80::1/64")])
def test_reject_address_on_down_fallback(version, cidr):
    family = "inet" if version == 4 else "inet6"
    addresses = f"2: tunl0    {family} {cidr} scope global\n"
    with pytest.raises(AssertionError, match="非 lo 接口不能配置"):
        _assert_isolated_network(_probe(links=_LO + _link(), **{f"addr{version}": addresses}))


@pytest.mark.parametrize("section,row,message", [
    ("addr4", "1: lo inet 192.0.2.1/24 scope global\n", "回环地址范围"),
    ("addr6", "1: lo inet6 fe80::1/64 scope link\n", "回环地址范围"),
    ("addr4", "9: lo inet 127.0.0.1/8 scope host\n", "地址接口或协议不符"),
    ("addr4", "1: lo inet6 ::1/128 scope host\n", "地址接口或协议不符"),
])
def test_reject_invalid_loopback_address(section, row, message):
    with pytest.raises(AssertionError, match=message):
        _assert_isolated_network(_probe(**{section: row}))


@pytest.mark.parametrize("section,row", [
    ("route4", "default via 192.0.2.1 dev eth0\n"),
    ("route6", "default via fe80::1 dev eth0\n"),
    ("route4", "192.0.2.0/24 dev tunl0 table 123 scope link\n"),
    ("route6", "2001:db8::/64 dev ip6tnl0 table 123 metric 1\n"),
    ("route4", "local 127.0.0.1 dev tunl0 table local\n"),
    ("route6", "local ::1 dev ip6tnl0 table local\n"),
    ("route4", "local 192.0.2.1 dev lo table local\n"),
    ("route6", "local 2001:db8::1 dev lo table local\n"),
    ("route4", "default dev lo table 123\n"),
    ("route6", "default dev lo table 123\n"),
    ("route4", "local 127.0.0.1 via 192.0.2.1 dev lo\n"),
    ("route6", "local ::1 dev lo nexthop via fe80::1\n"),
    ("route4", "local 127.0.0.1 dev lo dev eth0\n"),
    ("route4", "local 127.0.0.1 table local\n"),
])
def test_reject_external_routes_in_either_family_or_any_table(section, row):
    with pytest.raises(AssertionError):
        _assert_isolated_network(_probe(**{section: row}))


@pytest.mark.parametrize("links,message", [
    ("", "缺少 lo"), (_link(), "缺少 lo"),
    (_LO.replace("LOOPBACK,", ""), "lo 必须是回环接口"),
    (_LO + _LO, "接口名称或索引重复"),
    (_LO + _link(index=1), "接口名称或索引重复"),
    ("malformed\n", "无法解析接口信息"),
])
def test_reject_missing_or_invalid_loopback_and_duplicate_links(links, message):
    with pytest.raises(AssertionError, match=message):
        _assert_isolated_network(_probe(links=links))


@pytest.mark.parametrize("output", [
    b"", _probe()[:-4], _probe() + b"unexpected\n", b"\xff",
    _probe().replace(b"ADDR6\n", b""),
    _probe(addr4="malformed\n"), _probe(route6="malformed\n"),
    _probe(addr4="1: lo inet invalid scope host\n"),
    _probe(route4="local invalid dev lo\n"),
])
def test_reject_truncated_or_malformed_probe(output):
    with pytest.raises(AssertionError):
        _assert_isolated_network(output)
