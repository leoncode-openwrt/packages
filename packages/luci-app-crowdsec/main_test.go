package main

import (
	"strings"
	"testing"
)

func TestAddresses(t *testing.T) {
	for _, s := range []string{"127.0.0.1", "::1", "10.0.0.1", "100.64.1.2", "::ffff:10.0.0.1", "fc00::1", "1.2.3.4;id", "--all", "fe80::a%eth0"} {
		if allowed(s) {
			t.Fatal(s)
		}
	}
	for _, s := range []string{"1.1.1.1", "2606:4700:4700::1111"} {
		if !allowed(s) {
			t.Fatal(s)
		}
	}
}
func TestPages(t *testing.T) {
	raw := "id,source,ip,reason,action,country,as,events_count,expiration,simulated,alert_id\n" + strings.Repeat("12,CAPI,Ip:2001:db8::1,\"ssh, test\",ban,DE,,0,1h,false,1\n", 51)
	m := selectRows(raw, Request{Page: 1, Query: "de"}, nil)
	if m["found"] != 51 || len(m["rows"].([][]string)) != 1 || m["rows"].([][]string)[0][1] != "2001:db8::1" {
		t.Fatal(m)
	}
	if selectRows(raw, Request{Origin: "cscli"}, nil)["found"] != 0 {
		t.Fatal("origin")
	}
}
