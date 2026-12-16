package main

import (
	"context"
	"encoding/csv"
	"encoding/json"
	"fmt"
	"net/netip"
	"os"
	"os/exec"
	"strconv"
	"strings"
	"time"

	mm "github.com/oschwald/maxminddb-golang"
)

type M map[string]any
type Request struct {
	Query, Origin, IP, Duration string
	Page, ID                    int
}

var methods = M{"capi": M{}, "status": M{}, "alerts": M{}, "blocks": M{"query": "", "origin": "", "page": 0}, "ban": M{"ip": "", "duration": ""}, "unban": M{"id": 0}}

func run(name string, args ...string) (string, bool) {
	ctx, cancel := context.WithTimeout(context.Background(), 7*time.Second)
	defer cancel()
	b, err := exec.CommandContext(ctx, name, args...).Output()
	return string(b), err == nil
}
func cli(args ...string) (string, bool) { return run("/usr/bin/cscli", args...) }
func fail() M                           { return M{"error": "CrowdSec-Anfrage fehlgeschlagen. Dienst und Protokoll prüfen."} }
func status() M {
	m := M{}
	b, ok := cli("bouncers", "list", "-o", "raw")
	m["engine"] = ok
	if ok {
		r := csv.NewReader(strings.NewReader(b))
		r.Read()
		for {
			row, e := r.Read()
			if e != nil {
				break
			}
			if len(row) >= 5 && row[4] == "crowdsec-firewall-bouncer" && row[2] == "validated" && (row[1] == "127.0.0.1" || row[1] == "::1") {
				m["pull"] = row[3]
			}
		}
	}
	b, ok = run("/usr/sbin/nft", "-j", "list", "counters")
	var data struct {
		Nftables []struct {
			Counter struct {
				Table, Name string
				Packets     uint64
			}
		}
	}
	if ok && json.Unmarshal([]byte(b), &data) == nil {
		for _, c := range data.Nftables {
			n := c.Counter
			if n.Table != "crowdsec" && n.Table != "crowdsec6" {
				continue
			}
			if n.Name == "processed" || strings.HasPrefix(n.Name, n.Table+"-blacklists") {
				k := n.Table + "Drop"
				if n.Name == "processed" {
					k = n.Table + "Seen"
				}
				old, _ := m[k].(uint64)
				m[k] = old + n.Packets
			}
		}
	}
	return m
}
func country(db *mm.Reader, s string) string {
	ip, e := netip.ParseAddr(s)
	if e != nil || db == nil {
		return ""
	}
	var row struct {
		Country struct {
			ISO string `maxminddb:"iso_code"`
		} `maxminddb:"country"`
	}
	db.Lookup(ip.AsSlice(), &row)
	return row.Country.ISO
}
func blocks(q Request) M {
	if q.Page < 0 || q.Page > 100000 || len(q.Query) > 128 {
		return fail()
	}
	raw, ok := cli("decisions", "list", "-a", "-l", "0", "-o", "raw")
	if !ok {
		return fail()
	}
	db, _ := mm.Open("/srv/crowdsec/data/GeoLite2-City.mmdb")
	if db != nil {
		defer db.Close()
	}
	return selectRows(raw, q, db)
}
func selectRows(raw string, q Request, db *mm.Reader) M {
	rows := [][]string{}
	total, found, community := 0, 0, 0
	r := csv.NewReader(strings.NewReader(raw))
	records, e := r.ReadAll()
	if e != nil {
		return fail()
	}
	needle := strings.ToLower(strings.TrimSpace(q.Query))
	for i, a := range records {
		if i == 0 {
			continue
		}
		if len(a) < 10 {
			return fail()
		}
		if a[4] != "ban" || a[9] == "true" {
			continue
		}
		total++
		if a[1] == "CAPI" {
			community++
		}
		if q.Origin != "" && q.Origin != a[1] {
			continue
		}
		_, ip, _ := strings.Cut(a[2], ":")
		match := strings.Contains(strings.ToLower(ip+" "+a[3]+" "+a[1]), needle)
		if !match && len(needle) != 2 {
			continue
		}
		if a[5] == "" && (!match || found >= q.Page*50 && len(rows) < 50) {
			a[5] = country(db, ip)
		}
		if !match && !strings.EqualFold(a[5], needle) {
			continue
		}
		if found >= q.Page*50 && len(rows) < 50 {
			rows = append(rows, []string{a[0], ip, a[5], a[1], a[3], a[8]})
		}
		found++
	}
	return M{"rows": rows, "total": total, "found": found, "community": community}
}
func alerts() M {
	raw, ok := cli("alerts", "list", "-l", "50", "-o", "raw")
	if !ok {
		return fail()
	}
	records, e := csv.NewReader(strings.NewReader(raw)).ReadAll()
	if e != nil {
		return fail()
	}
	rows := [][]string{}
	for i, a := range records {
		if i > 0 && len(a) >= 8 {
			rows = append(rows, []string{a[7], a[2], a[4], a[3], a[6]})
		}
	}
	return M{"rows": rows}
}
func allowed(ip string) bool {
	a, e := netip.ParseAddr(ip)
	if e != nil || a.Zone() != "" || a.Is4In6() || !a.IsGlobalUnicast() || a.IsPrivate() {
		return false
	}
	for _, p := range []string{"100.64.0.0/10", "0.0.0.0/8", "240.0.0.0/4", "198.18.0.0/15", "fd7a:115c:a1e0::/48"} {
		if netip.MustParsePrefix(p).Contains(a) {
			return false
		}
	}
	return true
}
func call(method string, q Request) M {
	switch method {
	case "capi":
		out, ok := cli("capi", "status")
		return M{"connected": ok && !strings.Contains(out, "failed")}
	case "status":
		return status()
	case "blocks":
		return blocks(q)
	case "alerts":
		return alerts()
	case "ban":
		if !allowed(q.IP) || !(q.Duration == "15m" || q.Duration == "1h" || q.Duration == "4h" || q.Duration == "24h") {
			return M{"error": "Bitte eine öffentliche IP-Adresse und eine gültige Dauer wählen."}
		}
		if _, ok := cli("decisions", "add", "-i", q.IP, "-d", q.Duration, "-R", "LuCI"); ok {
			return M{"ok": true}
		}
	case "unban":
		if q.ID > 0 {
			if _, ok := cli("decisions", "delete", "--id", strconv.Itoa(q.ID)); ok {
				return M{"ok": true}
			}
		}
	}
	return fail()
}
func main() {
	if len(os.Args) == 2 && os.Args[1] == "list" {
		json.NewEncoder(os.Stdout).Encode(methods)
		return
	}
	var q Request
	if len(os.Args) != 3 || os.Args[1] != "call" || json.NewDecoder(os.Stdin).Decode(&q) != nil {
		fmt.Println("{}")
		return
	}
	json.NewEncoder(os.Stdout).Encode(call(os.Args[2], q))
}
