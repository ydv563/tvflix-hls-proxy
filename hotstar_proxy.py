from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs, quote, urljoin
from curl_cffi import requests
import json
import os
import re
import time

# ------------------------------------------------------------------
# OPTIONAL PROXY:
# - Leave empty ("") when running on your PC (uses your Indian IP).
# - Set to "http://user:pass@in-proxy-ip:port" if running on a US
#   cloud server like Back4App.
# ------------------------------------------------------------------
PROXY_URL = os.environ.get("PROXY_URL", "").strip()
PROXIES = {"http": PROXY_URL, "https": PROXY_URL} if PROXY_URL else None

WATCH_API = (
    "https://www.hotstar.com/api/internal/bff/v2/pages/watch"
    "?content_id=1271698275"
    "&client_capabilities=%7B%22ads%22%3A%5B%22non_ssai%22%5D%2C%22audio_channel%22%3A%5B%22stereo%22%5D%2C%22container%22%3A%5B%22fmp4%22%2C%22fmp4br%22%2C%22ts%22%5D%2C%22dvr%22%3A%5B%22short%22%5D%2C%22dynamic_range%22%3A%5B%22sdr%22%5D%2C%22encryption%22%3A%5B%22widevine%22%2C%22plain%22%5D%2C%22ladder%22%3A%5B%22web%22%2C%22tv%22%2C%22phone%22%5D%2C%22package%22%3A%5B%22dash%22%2C%22hls%22%5D%2C%22resolution%22%3A%5B%22sd%22%2C%22hd%22%2C%22fhd%22%5D%2C%22video_codec%22%3A%5B%22h264%22%5D%2C%22video_codec_non_secure%22%3A%5B%22h265%22%2C%22h264%22%5D%7D"
    "&drm_parameters=%7B%22hdcp_version%22%3A%5B%22HDCP_V2_2%22%5D%2C%22widevine_security_level%22%3A%5B%22SW_SECURE_DECODE%22%5D%2C%22playready_security_level%22%3A%5B%5D%7D"
    "&request_features=consent_supported"
)

START_API = "https://www.hotstar.com/api/internal/bff/v2/start"
START_PAYLOAD = {
    "deeplink_url": "/in/shows/bbs20-24-hrs-channel-deferred/1271698275/live/watch?client_capabilities=%7B%22ads%22%3A%5B%22non_ssai%22%5D%2C%22audio_channel%22%3A%5B%22stereo%22%5D%2C%22container%22%3A%5B%22fmp4%22%2C%22fmp4br%22%2C%22ts%22%5D%2C%22dvr%22%3A%5B%22short%22%5D%2C%22dynamic_range%22%3A%5B%22sdr%22%5D%2C%22encryption%22%3A%5B%22widevine%22%2C%22plain%22%5D%2C%22ladder%22%3A%5B%22web%22%2C%22tv%22%2C%22phone%22%5D%2C%22package%22%3A%5B%22dash%22%2C%22hls%22%5D%2C%22resolution%22%3A%5B%22sd%22%2C%22hd%22%2C%22fhd%22%5D%2C%22video_codec%22%3A%5B%22h264%22%5D%2C%22video_codec_non_secure%22%3A%5B%22h265%22%2C%22h264%22%5D%7D&drm_parameters=%7B%22hdcp_version%22%3A%5B%22HDCP_V2_2%22%5D%2C%22widevine_security_level%22%3A%5B%22SW_SECURE_DECODE%22%5D%2C%22playready_security_level%22%3A%5B%5D%7D&request_features=consent_supported",
    "app_launch_count": 27,
}

HS_USER_TOKEN = os.environ.get(
    "HS_USER_TOKEN",
    "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJ7XCJoSWRcIjpcImNhYmY0MmUzOGY0NjQ2ODE5MzkxNTZkYzlmYWRiZGFkXCIsXCJwSWRcIjpcIjEyYTEyYjdhZTgyMDQxMzU5YWE5NDM5N2UzMzFiNWI1XCIsXCJkd0hpZFwiOlwiNzYzYzU2NGY5NGM4NTViNWZiZTE0NDFlYWRkNzEyY2Y3Mjc2MmYwN2Q0ZGM1OWE1ODdkMWNkYWU2YTQyZGUzM1wiLFwiZHdQaWRcIjpcIjQyZTFmMDk2YjkyZDk3YzhjYzAwODhiZjk0NDBhZGEyMDZlY2U5ZTkyOTc5MmFhN2Q3MmM1YjFhZTc5MDdiZDBcIixcIm9sZEhpZFwiOlwiY2FiZjQyZTM4ZjQ2NDY4MTkzOTE1NmRjOWZhZGJkYWRcIixcIm9sZFBpZFwiOlwiMTJhMTJiN2FlODIwNDEzNTlhYTk0Mzk3ZTMzMWI1YjVcIixcImlzUGlpVXNlck1pZ3JhdGVkXCI6ZmFsc2UsXCJuYW1lXCI6XCJIaW1hbnNodSBZYWRhdlwiLFwicGhvbmVcIjpcIjk3MjkwODA4ODJcIixcImlwXCI6XCIxNC4xMzkuMjQzLjExXCIsXCJjb3VudHJ5Q29kZVwiOlwiaW5cIixcImN1c3RvbWVyVHlwZVwiOlwibnVcIixcInR5cGVcIjpcInBob25lXCIsXCJpc0VtYWlsVmVyaWZpZWRcIjpmYWxzZSxcImlzUGhvbmVWZXJpZmllZFwiOnRydWUsXCJkZXZpY2VJZFwiOlwiMzNkZDZhLTk3MWM0Yi04YWVhZDMtOTMwNGMwXCIsXCJwcm9maWxlXCI6XCJBRFVMVFwiLFwidmVyc2lvblwiOlwidjJcIixcInN1YnNjcmlwdGlvbnNcIjp7XCJpblwiOnt9fSxcImVudFwiOlwiQ2hvS0Vnb0FDZzRTQlRVMU9ETTJFZ1UyTkRBME9SSUVPR1JZQVFvTEVna0lDamdCVU5BRldBRUt5Z0VLQlFvRENnRUFFc0FCRWdkaGJtUnliMmxrRWdOcGIzTVNDV0Z1WkhKdmFXUjBkaElHWm1seVpYUjJFZ2RoY0hCc1pYUjJFZ1J5YjJ0MUVnTjNaV0lTQkcxM1pXSVNCM1JwZW1WdWRIWVNCWGRsWW05ekVnWnFhVzl6ZEdJU0NtTm9jbTl0WldOaGMzUVNCSFIyYjNNU0JIQmpkSFlTQTJwcGJ4SUhhbWx2TFd4NVpoSUVlR0p2ZUJJTGNHeGhlWE4wWVhScGIyNFNER3BwYjNCb2IyNWxiR2wwWlJJTlptVmhkSFZ5WlcxdlltbHNaUm9DYzJRYUFtaGtJZ056WkhJcUJuTjBaWEpsYjFnQkVqSUlBUm9BSUFFd0FUb2ZDaHRJYjNSemRHRnlVSEpsYldsMWJTNUpUaTVOYjI1MGFDNHlPVGtRQVVJSEtQaVdpWUNNTkE9PVwiLFwiaXNzdWVkQXRcIjoxNzk2Nzc0OTM3OTYxLFwibWF0dXJpdHlMZXZlbFwiOlwiQVwiLFwiaW1nXCI6XCJcIixcImRwaWRcIjpcIjEyYTEyYjdhZTgyMDQxMzU5YWE5NDM5N2UzMzFiNWI1XCIsXCJzdFwiOjEsXCJkYXRhXCI6XCJDaTRJQUVJcUNpaENNMlF5T1dFNE5EWTNaR05tTkdZeE9EazFORFl3TURCa05XUTBNelJqT1RCNWVtNTBNVEJ0Q2hJSUFDSU9nQUVTaUFFQmtBRzhyLzdndWpNS0JBZ0FPZ0E9XCJ9IiwiaXNzIjoiVU0iLCJleHAiOjE3OTY4NjEzMzcsImp0aSI6ImNlYWIwZWZhNGJkODQzOWJhZWFmNTQ1MTU5NzhkNzU4IiwiaWF0IjoxNzk2Nzc0OTM3LCJhcHBJZCI6IiIsInRlbmFudCI6IiIsInZlcnNpb24iOiIxXzAiLCJhdWQiOiJ1bV9hY2Nlc3MifQ.PkDkgjce0ZkXFZxWKhGfo5aeE9dxEHZdE0Njh7QRwj4",
).strip()

HS_COOKIE = os.environ.get(
    "HS_COOKIE",
    "SELECTED__LANGUAGE=eng; deviceId=33dd6a-971c4b-8aead3-9304c0; _gcl_au=1.1.1566507837.1791824576; x-hs-setproxystate-ud=loc; _fbp=fb.1.1791824579093.132530914223591070; userCountryCode=in; _gid=GA1.2.782401005.1796766499; _abck=7228573D5CBDA6F8E8FABF5F6721209A~-1~YAAQNW4/F7U19haiAQAAEGKlVxGyYmTLL4FhZQXdfW/JIOUKIWA1V4LyDGzWvzgM27EvGl80E96xYrNpUyaDbAWVMjKhYCV/UAf5mywhownke/GrAh+bw4gG/K1QIEcwX61F4xxw1a75tOKmRShbvtgeul7gaDkDaKOf7TeVV5ergQre1Ynim0Nlyje0UqbTHFFdpaMvmogQmUrt6S0PlLYBMvQtSZwGoBQy30X89j6lr5NKFzx5Ay/eiD/mCmEdQxQfR8A9IOB45ZweXYd3e2pgiYeYT7841koNC9WLBC72VVxNPhxtIK+6Yq+U8zZc9zFBwqICh7Tej22vXjTdCXTcUHnA7hKrg8zU5lHPMPgNLcubBXzqH9pZwlxJRIePJ5jS6hh2iRRIZYrgHuY5OgMbGUZDHA7uFTZ3eX3hsrmsRniuFsfU/tGKH398e6M0BmFKCgPJH7FrRIvrYXbu6WqM8mi8motMI2eKpLVJoYlEorVFcGwlJXrSDNWrhqFupCsQzLso+EK+ipqOrNNZrr7fautpnTHZoqlxC9U1hpRE8ACuHArsdlsqzwXafj6GUXwd8toLjDtz4rMgQaDOy6hdbwnxklarS8PRS3II7k1KuGPPg1vLjrshAGhX+w64M2R1z2SldPidWaWlNPIsEmeJFIyMpsGM97e4YCCjNGYzJRzMYj0hbCYYR9BgZvHvf5x+l0VFFE3hkb70GDrCR59h6h0dABb+gsM33cSUEmGHUO9yx865a5Zf6R8wyj9XdvOnIa51h1yJDVgifZThytws9i5T3eS10XKD1uBzDaODFOsMBPOjtkcwD9NDTa/+ixmxwE+f4qXir6mCxKtCyPkkcYNvIHGCMmPQtksQGnBQLRtu7udkMHVuJuia5Tnqicbh9gYVuh31R8cNQSqSKeYgwLi9ueAbB+gDQxP3jKp0lKsixsLrFzf1WqGYX1etVCXB~-1~-1~-1~-1~-1; userHID=cabf42e38f464681939156dc9fadbdad; userPID=12a12b7ae82041359aa94397e331b5b5; loc=EOmx4tgGKAMilQKOkY7nF1H239cYw3HSm840YQxe2rC0SZTmIEBRDjoF99eA5ejKOnEDHoR01uKK%2BAMPA9uyuPCFKzW7prWfH3YCr4swZsqZ5QfneTip%2Ffg7yElt7hYumPb1Q8VOcVmqAXT4FDrg%2FaIj21mx1cakwIOmSYgw2DfwwOjTa7KiSJ%2FxH4vCsNYh%2BFuRwkWbFHjy6M2DbrnpGzNQelvNf%2F29uEowod1BA%2FBYlBrGoff3YiEkTtclKdJEU782X2e8ZWtyzw%2BFVE6LkjEN7lDpfMfTtis6HhLqZrs0Il8W4xogc5J6bYi%2FrWkRI3QAr60uzpCXKzd9U2d0p5BTXS%2ByiLHugBTLs7eELQBKBula5CwIePq9iwhwckoB; seo-referrer=https://www.google.com/; _ga=GA1.1.2095092633.1791824578; _uetsid=149044e0f35111f1ae1f9b57b8ef4900; _uetvid=c70ae800c65e11f190d8bfd92ff00c5a; _ga_VJTFGHZ5NH=GS2.2.s1796772639$o3$g1$t1796774931$j60$l0$h0; userUP=eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJ7XCJoSWRcIjpcImNhYmY0MmUzOGY0NjQ2ODE5MzkxNTZkYzlmYWRiZGFkXCIsXCJwSWRcIjpcIjEyYTEyYjdhZTgyMDQxMzU5YWE5NDM5N2UzMzFiNWI1XCIsXCJkd0hpZFwiOlwiNzYzYzU2NGY5NGM4NTViNWZiZTE0NDFlYWRkNzEyY2Y3Mjc2MmYwN2Q0ZGM1OWE1ODdkMWNkYWU2YTQyZGUzM1wiLFwiZHdQaWRcIjpcIjQyZTFmMDk2YjkyZDk3YzhjYzAwODhiZjk0NDBhZGEyMDZlY2U5ZTkyOTc5MmFhN2Q3MmM1YjFhZTc5MDdiZDBcIixcIm9sZEhpZFwiOlwiY2FiZjQyZTM4ZjQ2NDY4MTkzOTE1NmRjOWZhZGJkYWRcIixcIm9sZFBpZFwiOlwiMTJhMTJiN2FlODIwNDEzNTlhYTk0Mzk3ZTMzMWI1YjVcIixcImlzUGlpVXNlck1pZ3JhdGVkXCI6ZmFsc2UsXCJuYW1lXCI6XCJIaW1hbnNodSBZYWRhdlwiLFwicGhvbmVcIjpcIjk3MjkwODA4ODJcIixcImlwXCI6XCIxNC4xMzkuMjQzLjExXCIsXCJjb3VudHJ5Q29kZVwiOlwiaW5cIixcImN1c3RvbWVyVHlwZVwiOlwibnVcIixcInR5cGVcIjpcInBob25lXCIsXCJpc0VtYWlsVmVyaWZpZWRcIjpmYWxzZSxcImlzUGhvbmVWZXJpZmllZFwiOnRydWUsXCJkZXZpY2VJZFwiOlwiMzNkZDZhLTk3MWM0Yi04YWVhZDMtOTMwNGMwXCIsXCJwcm9maWxlXCI6XCJBRFVMVFwiLFwidmVyc2lvblwiOlwidjJcIixcInN1YnNjcmlwdGlvbnNcIjp7XCJpblwiOnt9fSxcImVudFwiOlwiQ2hvS0Vnb0FDZzRTQlRVMU9ETTJFZ1UyTkRBME9SSUVPR1JZQVFvTEVna0lDamdCVU5BRldBRUt5Z0VLQlFvRENnRUFFc0FCRWdkaGJtUnliMmxrRWdOcGIzTVNDV0Z1WkhKdmFXUjBkaElHWm1seVpYUjJFZ2RoY0hCc1pYUjJFZ1J5YjJ0MUVnTjNaV0lTQkcxM1pXSVNCM1JwZW1WdWRIWVNCWGRsWW05ekVnWnFhVzl6ZEdJU0NtTm9jbTl0WldOaGMzUVNCSFIyYjNNU0JIQmpkSFlTQTJwcGJ4SUhhbWx2TFd4NVpoSUVlR0p2ZUJJTGNHeGhlWE4wWVhScGIyNFNER3BwYjNCb2IyNWxiR2wwWlJJTlptVmhkSFZ5WlcxdlltbHNaUm9DYzJRYUFtaGtJZ056WkhJcUJuTjBaWEpsYjFnQkVqSUlBUm9BSUFFd0FUb2ZDaHRJYjNSemRHRnlVSEpsYldsMWJTNUpUaTVOYjI1MGFDNHlPVGtRQVVJSEtQaVdpWUNNTkE9PVwiLFwiaXNzdWVkQXRcIjoxNzk2Nzc0OTM3OTYxLFwibWF0dXJpdHlMZXZlbFwiOlwiQVwiLFwiaW1nXCI6XCJcIixcImRwaWRcIjpcIjEyYTEyYjdhZTgyMDQxMzU5YWE5NDM5N2UzMzFiNWI1XCIsXCJzdFwiOjEsXCJkYXRhXCI6XCJDaTRJQUVJcUNpaENNMlF5T1dFNE5EWTNaR05tTkdZeE9EazFORFl3TURCa05XUTBNelJqT1RCNWVtNTBNVEJ0Q2hJSUFDSU9nQUVTaUFFQmtBRzhyLzdndWpNS0JBZ0FPZ0E9XCJ9IiwiaXNzIjoiVU0iLCJleHAiOjE3OTY4NjEzMzcsImp0aSI6ImNlYWIwZWZhNGJkODQzOWJhZWFmNTQ1MTU5NzhkNzU4IiwiaWF0IjoxNzk2Nzc0OTM3LCJhcHBJZCI6IiIsInRlbmFudCI6IiIsInZlcnNpb24iOiIxXzAiLCJhdWQiOiJ1bV9hY2Nlc3MifQ.PkDkgjce0ZkXFZxWKhGfo5aeE9dxEHZdE0Njh7QRwj4; AK_SERVER_TIME=1796775064; bm_sz=53CEDB644264D61EB00EAE25C279B885~YAAQVW4/FzyH5B+iAQAAPLUjWALSwL3ZcxiOU1UbuIVtCOyq+E6rTXtLebDlYtL875CDkgvMLhov6PbjCG4R/T5ElTzXg2YvaZ/g5Jykdc2yq6TFb53Hu8S4kY4J8C87mSyBoy9BJSw8aafpofgO3K4jsAPkJMN/gNic7K4WnT4Vt0zE69XykYuIeQjLp0DbIrEaNE3jMko1eheQwfvU2BaHmegmJ53/i2lETWV9y69o13j8WABGAfxL3LpuqpEIr8LfvkTmeRve7vO6s5iEHC84OoZb9KGroiMmrq0u/g5lpghO1ETwqVSDNVH3kJiVvEttEyg+/e5lukyYTCslcRVOclnAj0U3azNIoPsVjCQYneP9ouWlU5LuGgmosxG9VA94DstniX2gsX+IMxkON6RiUQqPAnE4OFA819uDXqdl4Sj6FjCaWryh+2j+RNvC2GvGa+qS2C9SCncuqIMLtKZ4Sne7IaN5LDnHFochETCsD6w1yit/UPIxAlpnHRs27kf4Ds4QNPlxhPTSWSXf8Cor0aAWk6oDttAJjscCfFPRWC4f5eqhq8+HODJfNJnPFpBliQobIjOjQpgDssqPFPgzkg==~3290167~3749187; _ga_EPJ8DYH89Z=GS2.1.s1796772638$o8$g1$t1796775064$j60$l0$h0; _ga_2PV8LWETCX=GS2.1.s1796772639$o8$g1$t1796775064$j60$l0$h0; _ga_QV5FD29XJC=GS2.1.s1796772638$o8$g1$t1796775064$j60$l0$h0; appLaunchCounter=27",
).strip()

HS_DEVICE_ID = os.environ.get("HS_DEVICE_ID", "33dd6a-971c4b-8aead3-9304c0").strip()

cdn_session = requests.Session(impersonate="chrome131")
if PROXIES:
    cdn_session.proxies.update(PROXIES)

CDN_HEADERS = {
    "Referer": "https://www.hotstar.com/",
    "Origin": "https://www.hotstar.com",
}

CACHE_TTL = 20 * 60
cached_url = None
cached_at = 0


def api_headers():
    return {
        "Accept": "application/json, text/plain, */*",
        "Referer": "https://www.hotstar.com/",
        "Origin": "https://www.hotstar.com",
        "x-hs-platform": "web",
        "x-country-code": "in",
        "x-hs-accept-language": "eng",
        "x-hs-client": "platform:web;app_version:26.12.03.0;browser:Chrome;schema_version:0.0.1458",
        "x-hs-device-id": HS_DEVICE_ID,
        "x-hs-usertoken": HS_USER_TOKEN,
        "Cookie": HS_COOKIE,
    }


def extract_m3u8(raw_text):
    clean = raw_text.replace("\\/", "/").replace("\\u0026", "&")
    matches = re.findall(r'https://[^\s"\'<>]+?\.m3u8[^\s"\'<>]*', clean)
    for url in matches:
        if "master" in url or "hdnea=" in url:
            return url
    return matches[0] if matches else None


def get_fresh_url():
    global cached_url, cached_at
    if cached_url and (time.time() - cached_at) < CACHE_TTL:
        return cached_url

    headers = api_headers()

    # 1. Try direct Watch API first
    res = requests.get(
        WATCH_API, headers=headers, proxies=PROXIES, impersonate="chrome131", timeout=15
    )
    fresh = extract_m3u8(res.text) if res.status_code == 200 else None

    # 2. Fallback to POST /start
    if not fresh:
        headers_post = {**headers, "Content-Type": "application/json"}
        res2 = requests.post(
            START_API,
            json=START_PAYLOAD,
            headers=headers_post,
            proxies=PROXIES,
            impersonate="chrome131",
            timeout=15,
        )
        fresh = extract_m3u8(res2.text) if res2.status_code == 200 else None
        if not fresh:
            raise RuntimeError(
                f"Watch={res.status_code} (len={len(res.content)}), "
                f"Start={res2.status_code} (len={len(res2.content)}). "
                f"Preview: {res2.text[:300]}"
            )

    cached_url = fresh
    cached_at = time.time()
    return cached_url


def build_child_url(rel_or_abs, base_url):
    abs_url = urljoin(base_url, rel_or_abs)
    base_query = urlparse(base_url).query
    if base_query and "?" not in abs_url:
        abs_url = f"{abs_url}?{base_query}"
    return abs_url


def rewrite_m3u8(text, base_url, host_origin):
    out = []
    for line in text.splitlines():
        s = line.strip()
        if not s:
            out.append(line)
        elif s.startswith("#"):
            if 'URI="' in line:
                line = re.sub(
                    r'URI="([^"]+)"',
                    lambda m: f'URI="{host_origin}/proxy?url={quote(build_child_url(m.group(1), base_url), safe="")}"',
                    line,
                )
            out.append(line)
        else:
            child_url = build_child_url(s, base_url)
            out.append(f"{host_origin}/proxy?url={quote(child_url, safe='')}")
    return "\n".join(out)


class ProxyHandler(BaseHTTPRequestHandler):
    def get_origin(self):
        # Automatically uses https:// when accessed through Cloudflare Tunnel
        proto = self.headers.get("X-Forwarded-Proto", "http")
        host = self.headers.get("Host", "127.0.0.1:8080")
        return f"{proto}://{host}"

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "*")
        self.end_headers()

    def do_GET(self):
        parsed = urlparse(self.path)
        host_origin = self.get_origin()

        try:
            if parsed.path == "/debug":
                r = requests.get(
                    WATCH_API,
                    headers=api_headers(),
                    proxies=PROXIES,
                    impersonate="chrome131",
                    timeout=15,
                )
                info = json.dumps({
                    "using_proxy": bool(PROXY_URL),
                    "watch_status": r.status_code,
                    "watch_bytes": len(r.content),
                    "watch_preview": r.text[:300],
                }).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(info)
                return

            if parsed.path == "/live.m3u8":
                master_url = get_fresh_url()
                r = cdn_session.get(master_url, headers=CDN_HEADERS, timeout=15)
                body = rewrite_m3u8(r.text, r.url, host_origin).encode("utf-8")
                self.send_response(r.status_code)
                self.send_header("Content-Type", "application/vnd.apple.mpegurl")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(body)
                return

            if parsed.path == "/proxy":
                target = parse_qs(parsed.query).get("url", [""])[0]
                if not target:
                    self.send_response(400)
                    self.end_headers()
                    self.wfile.write(b"Missing url parameter")
                    return
                r = cdn_session.get(target, headers=CDN_HEADERS, timeout=15)
                ctype = r.headers.get("Content-Type", "video/mp2t")
                if ".m3u8" in target or "mpegurl" in ctype.lower():
                    body = rewrite_m3u8(r.text, r.url, host_origin).encode("utf-8")
                    ctype = "application/vnd.apple.mpegurl"
                else:
                    body = r.content

                self.send_response(r.status_code)
                self.send_header("Content-Type", ctype)
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(body)
                return

            self.send_response(200)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(b"TVFLIX Hotstar Proxy Ready. Open /live.m3u8 or /debug")
        except Exception as e:
            self.send_response(502)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(f"Error: {e}".encode("utf-8"))


if __name__ == "__main__":
    print("Proxy running on http://127.0.0.1:8080/live.m3u8")
    ThreadingHTTPServer(("0.0.0.0", 8080), ProxyHandler).serve_forever()