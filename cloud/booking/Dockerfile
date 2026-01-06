FROM denoland/deno:2.5.6

WORKDIR /app

COPY . .

RUN deno cache booking/main.ts

EXPOSE 8001

CMD ["deno", "run", "--allow-net", "--allow-env", "--env-file=.env", "booking/main.ts"]
