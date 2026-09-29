package com.interview.shortener.models;

import java.net.URI;
import java.net.URISyntaxException;

/** URL 与短码工具函数 */
public final class UrlUtils {

    private UrlUtils() {
    }

    /** 校验是否为合法的 HTTP/HTTPS URL。 */
    public static boolean isValidUrl(String url) {
        if (url == null || url.isEmpty()) {
            return false;
        }
        try {
            URI parsed = new URI(url);
            String scheme = parsed.getScheme();
            return ("http".equalsIgnoreCase(scheme) || "https".equalsIgnoreCase(scheme))
                    && parsed.getHost() != null
                    && !parsed.getHost().isEmpty();
        } catch (URISyntaxException e) {
            return false;
        }
    }

    /** 校验自定义短码格式（4-16 位 [A-Za-z0-9_-]）。 */
    public static boolean isValidCustomCode(String code) {
        return code != null && code.matches("^[A-Za-z0-9_-]{4,16}$");
    }

    /** 提取 URL 的 host 部分（含端口，如 example.com:8080）。无法解析返回 null。 */
    public static String extractHost(String url) {
        try {
            URI parsed = new URI(url);
            int port = parsed.getPort();
            if (parsed.getHost() == null) {
                return null;
            }
            return port == -1 ? parsed.getHost() : parsed.getHost() + ":" + port;
        } catch (URISyntaxException e) {
            return null;
        }
    }
}
