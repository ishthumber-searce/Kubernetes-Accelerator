FROM nginx:alpine AS stage1
MAINTAINER ops@example.com
ENV APP_ENV=production
WORKDIR /app
RUN pip install -r requirements.txt
ONBUILD COPY . /tmp/onb
SHELL ["/bin/sh","-c"]
STOPSIGNAL SIGKILL
USER nginx
VOLUME ["/var/cache/nginx"]
EXPOSE 8080
HEALTHCHECK CMD curl -f http://localhost:8080/
ENTRYPOINT ["python"]
CMD ["python","main.py"]