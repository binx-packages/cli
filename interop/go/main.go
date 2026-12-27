// Reads command lines, one JSON list a line, and prints what pflag makes of
// each. See interop/compare.py.
package main

import (
	"bufio"
	"encoding/json"
	"fmt"
	"os"
	"strings"

	"github.com/spf13/pflag"
)

func main() {
	in := bufio.NewScanner(os.Stdin)
	in.Buffer(nil, 1<<20)
	out := bufio.NewWriter(os.Stdout)
	defer out.Flush()
	for in.Scan() {
		var args []string
		if err := json.Unmarshal(in.Bytes(), &args); err != nil {
			panic(err)
		}
		f := pflag.NewFlagSet("box", pflag.ContinueOnError)
		f.Usage = func() {}
		all := f.BoolP("all", "a", false, "")
		brief := f.BoolP("brief", "b", false, "")
		city := f.StringP("city", "c", "", "")
		size := f.IntP("size", "s", 1, "")
		ratio := f.Float64P("ratio", "r", 0, "")
		verbose := f.CountP("verbose", "v", "")
		tag := f.StringArrayP("tag", "t", nil, "")
		ids := f.IntSliceP("ids", "i", nil, "")
		var answer map[string]string
		if err := f.Parse(args); err != nil {
			answer = map[string]string{"error": err.Error()}
		} else {
			answer = map[string]string{
				"all": fmt.Sprint(*all), "brief": fmt.Sprint(*brief), "city": *city, "size": fmt.Sprint(*size),
				"ratio": fmt.Sprint(*ratio), "verbose": fmt.Sprint(*verbose), "tag": strings.Join(*tag, "|"),
				"ids":   strings.ReplaceAll(strings.Trim(fmt.Sprint(*ids), "[]"), " ", "|"),
				"words": strings.Join(f.Args(), "|"),
			}
		}
		text, _ := json.Marshal(answer)
		out.Write(append(text, '\n'))
	}
}
