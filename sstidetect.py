#!/usr/bin/env python3
import requests
import urllib.parse
import concurrent.futures
import argparse

# Payloads for different template engines
PAYLOADS = {
    "Jinja2": "{{123*1000}}",
    "Twig": "{{123*1000}}",
    "Freemarker": "${123*1000}",
    "Velocity": "#set($x=123*1000) $x",
    "ERB": "<%= 123*1000 %>",
    "Smarty": "{123*1000}"
}

EXPECTED_OUTPUT = "123000"  # Expected result from payload


def test_url(url):
    parsed_url = urllib.parse.urlparse(url)
    params = dict(urllib.parse.parse_qsl(parsed_url.query))
    results = []

    if not params:
        return [f"[!] No query parameters found in: {url}"]

    for param in params:
        for engine, payload in PAYLOADS.items():
            test_params = params.copy()
            test_params[param] = payload
            test_query = urllib.parse.urlencode(test_params)
            test_url = parsed_url._replace(query=test_query).geturl()

            try:
                resp = requests.get(test_url, timeout=5)
                if EXPECTED_OUTPUT in resp.text:
                    results.append(f"{test_url} -> Possible SSTI in '{param}' using {engine} payload!")
            except Exception as e:
                results.append(f"[!] Error testing {test_url} with {engine}: {e}")

    return results


def main():
    parser = argparse.ArgumentParser(description="SSTI Detector - Test multiple URLs for Server-Side Template Injection")
    parser.add_argument("--urls", required=True, help="Path to file containing list of URLs with parameters")
    parser.add_argument("--threads", type=int, default=5, help="Number of threads to use (default: 5)")
    parser.add_argument("--output", help="Optional output file to save results")

    args = parser.parse_args()

    try:
        with open(args.urls, "r") as f:
            urls = [line.strip() for line in f if line.strip()]
    except FileNotFoundError:
        print(f"[!] File not found: {args.urls}")
        return

    #print(f"[i] Loaded {len(urls)} URLs | Using {args.threads} threads")
    if args.output:
        print(f"[i] Results will be saved to: {args.output}")
        open(args.output, "w").close()

    all_results = []

    with concurrent.futures.ThreadPoolExecutor(max_workers=args.threads) as executor:
        future_to_url = {executor.submit(test_url, url): url for url in urls}

        for future in concurrent.futures.as_completed(future_to_url):
            results = future.result()
            for line in results:
                print(line)
                all_results.append(line)

    if args.output:
        with open(args.output, "w") as f:
            for line in all_results:
                f.write(line + "\n")
        print(f"[✓] Results saved to {args.output}")


if __name__ == "__main__":
    main()
