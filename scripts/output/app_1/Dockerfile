FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt /app/
COPY . /app/
RUN pip install -r requirements.txt
ENV APP_ENV=production
EXPOSE 8080
ENTRYPOINT ['python']
CMD ['python', 'main.py']