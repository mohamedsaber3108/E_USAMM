# WT-02b: send share and search bots to the Django SEO shell (WT-02a).
# Included by deploy/nginx-eusam.conf at /etc/nginx/eusam/seo-shell.inc.
# This repo file is the ON version. The OFF version is an EMPTY file.
# The deploy sheet turns it ON only after WT_SEO_SHELL_ENABLED is ON in Django
# and a direct call of /seo/shell/ returns 200.
# Only GET and HEAD from a bot in $wt_seo_bot go to the shell. Everyone else gets the SPA.
# If the shell answers 404, 502 or 503, the bot gets the SPA index.html too.
# These locations come before the T-21a /courses/ location, so they win for these paths.

location = / {
    recursive_error_pages on;
    error_page 418 = @wt_seo_root;
    set $wt_go "$wt_seo_bot$request_method";
    if ($wt_go ~ "^1(GET|HEAD)$") {
        return 418;
    }
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains; preload" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header Vary User-Agent always;
    try_files /index.html =404;
}

location ~ ^/courses/[A-Za-z0-9_-]+/?$ {
    recursive_error_pages on;
    error_page 418 = @wt_seo_course;
    set $wt_go "$wt_seo_bot$request_method";
    if ($wt_go ~ "^1(GET|HEAD)$") {
        return 418;
    }
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains; preload" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header Vary User-Agent always;
    try_files /index.html =404;
}

location ~ ^/programs/[A-Za-z0-9_-]+/?$ {
    recursive_error_pages on;
    error_page 418 = @wt_seo_program;
    set $wt_go "$wt_seo_bot$request_method";
    if ($wt_go ~ "^1(GET|HEAD)$") {
        return 418;
    }
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains; preload" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header Vary User-Agent always;
    try_files /index.html =404;
}

location ~ "^/certificates/verify/[A-Za-z0-9_-]{1,100}/?$" {
    recursive_error_pages on;
    error_page 418 = @wt_seo_cert;
    set $wt_go "$wt_seo_bot$request_method";
    if ($wt_go ~ "^1(GET|HEAD)$") {
        return 418;
    }
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains; preload" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header Vary User-Agent always;
    try_files /index.html =404;
}

location @wt_seo_root {
    recursive_error_pages on;
    proxy_intercept_errors on;
    error_page 404 502 503 = @wt_spa;
    add_header Vary User-Agent always;
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains; preload" always;
    add_header X-Content-Type-Options "nosniff" always;
    rewrite ^ /seo/shell/ break;
    proxy_pass http://127.0.0.1:8002;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-Proto $scheme;
}

location @wt_seo_course {
    recursive_error_pages on;
    proxy_intercept_errors on;
    error_page 404 502 503 = @wt_spa;
    add_header Vary User-Agent always;
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains; preload" always;
    add_header X-Content-Type-Options "nosniff" always;
    rewrite ^/courses/([A-Za-z0-9_-]+)/?$ /seo/shell/courses/$1/ break;
    proxy_pass http://127.0.0.1:8002;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-Proto $scheme;
}

location @wt_seo_program {
    recursive_error_pages on;
    proxy_intercept_errors on;
    error_page 404 502 503 = @wt_spa;
    add_header Vary User-Agent always;
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains; preload" always;
    add_header X-Content-Type-Options "nosniff" always;
    rewrite ^/programs/([A-Za-z0-9_-]+)/?$ /seo/shell/programs/$1/ break;
    proxy_pass http://127.0.0.1:8002;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-Proto $scheme;
}

location @wt_seo_cert {
    recursive_error_pages on;
    proxy_intercept_errors on;
    error_page 404 502 503 = @wt_spa;
    add_header Vary User-Agent always;
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains; preload" always;
    add_header X-Content-Type-Options "nosniff" always;
    rewrite ^/certificates/verify/([A-Za-z0-9_-]+)/?$ /seo/shell/certificates/verify/$1/ break;
    proxy_pass http://127.0.0.1:8002;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-Proto $scheme;
}

# Fallback: the plain SPA page.
location @wt_spa {
    add_header Vary User-Agent always;
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains; preload" always;
    add_header X-Content-Type-Options "nosniff" always;
    try_files /index.html =404;
}
