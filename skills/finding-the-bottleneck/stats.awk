# Medians from "window<TAB>seconds" lines, sorted by window and then by seconds (sort -t "$tab" -k1,1 -k2,2n).
# Prints "window<TAB>n<TAB>median<TAB>p75<TAB>low<TAB>high", in seconds.
#   median: the middle value; with an even count, the mean of the two middle values.
#   p75:    the value at rank ceil(0.75 * n).
#   low, high: a 95% confidence range for the median from order statistics (the k-th smallest and largest values,
#           with k the largest rank where a fair binomial puts at most 2.5% below it). "-" when n is too small.
BEGIN { FS = "\t"; OFS = "\t" }
$2 !~ /^[0-9]+$/ { next }
$1 != win { flush(); win = $1; n = 0 }
{ v[++n] = $2 + 0 }
END { flush() }
function flush(   mid, r, k, i, lt, cdf, lo, hi) {
  if (n == 0) return
  mid = (n % 2) ? v[(n + 1) / 2] : (v[n / 2] + v[n / 2 + 1]) / 2
  r = int(0.75 * n); if (r < 0.75 * n) r++
  # P(X <= i) for X ~ Binomial(n, 1/2), in log space to stay in range.
  k = 0; cdf = 0; lt = n * log(0.5)
  for (i = 0; i < n; i++) {
    cdf += exp(lt)
    if (cdf > 0.025) break
    k = i + 1
    lt += log(n - i) - log(i + 1)
  }
  lo = (k >= 1) ? v[k] : "-"
  hi = (k >= 1) ? v[n - k + 1] : "-"
  print win, n, int(mid + 0.5), v[r], lo, hi
  n = 0
}
