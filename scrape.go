package main

import (
	"fmt"

	"github.com/gocolly/colly"
)

func main(){
	scrapeUrl := "www.fender.com/collections/electric-guitars"

	c := colly.NewCollector(colly.AllowedDomains("https://www.fender.com", "www.fender.com", "fender.com"))

	c.OnHTML("div", func(h *colly.HTMLElement){
		fmt.Print(h)
	})

	c.OnError(func(r *colly.Response, err error) {
		fmt.Print(err.Error())
	})

	c.Visit(scrapeUrl)
}