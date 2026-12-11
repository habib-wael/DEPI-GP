FROM nginx:stable-alpine
COPY nginx.container.conf /etc/nginx/conf.d/default.conf
COPY frontend/ /usr/share/nginx/html/
EXPOSE 8081
