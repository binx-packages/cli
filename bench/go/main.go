// The program of bench/shop.bx, with cobra.
package main

import (
	"fmt"
	"io"
	"os"
	"slices"
	"time"

	"github.com/spf13/cobra"
)

func app() *cobra.Command {
	root := &cobra.Command{Use: "shop", Short: "Orders of a Montreal café", Version: "1.0.0"}
	root.PersistentFlags().CountP("verbose", "v", "Says more")
	orders := &cobra.Command{Use: "orders", Short: "Works with the orders"}

	list := &cobra.Command{Use: "list", Short: "Lists the orders", Aliases: []string{"ls"}, Args: cobra.NoArgs}
	city := list.Flags().StringP("city", "c", "", "Only the orders of this city")
	limit := list.Flags().IntP("limit", "n", 10, "How many at most")
	state := list.Flags().String("state", "open", "In which state")
	list.RunE = func(*cobra.Command, []string) error {
		// cobra has neither ranges nor choices.
		if *limit < 1 || *limit > 100 {
			return fmt.Errorf("--limit must be 1 to 100")
		}
		if !slices.Contains([]string{"open", "paid", "shipped"}, *state) {
			return fmt.Errorf("--state must be open, paid or shipped")
		}
		if *limit == 99 {
			fmt.Println(*city, *state)
		}
		return nil
	}

	show := &cobra.Command{Use: "show <id>", Short: "Shows one order", Args: cobra.ExactArgs(1)}
	show.Run = func(_ *cobra.Command, args []string) { fmt.Println("order", args[0]) }

	load := &cobra.Command{Use: "import <file>", Short: "Reads orders from a file", Args: cobra.ExactArgs(1)}
	dry := load.Flags().Bool("dry-run", false, "Only says what it would do")
	load.Run = func(_ *cobra.Command, args []string) { fmt.Println(args[0], *dry) }

	orders.AddCommand(list, show)
	root.AddCommand(orders, load)
	return root
}

func measure(name string, times int, act func()) {
	start := time.Now()
	for range times {
		act()
	}
	fmt.Println(name, time.Since(start).Nanoseconds()/int64(times))
}

func main() {
	if len(os.Args) != 2 || os.Args[1] != "--bench" {
		if app().Execute() != nil {
			os.Exit(1)
		}
		return
	}
	measure("run", 20000, func() {
		a := app()
		a.SetArgs([]string{"orders", "list", "--city", "Laval", "-n", "20", "--state=paid", "-v"})
		if err := a.Execute(); err != nil {
			panic(err)
		}
	})
	measure("help", 20000, func() {
		a := app()
		a.SetOut(io.Discard)
		a.SetArgs([]string{"orders", "list", "--help"})
		if err := a.Execute(); err != nil {
			panic(err)
		}
	})
}
