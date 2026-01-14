import { defineConfig } from "drizzle-kit";

const host = Deno.env.get("MYSQL_HOST") ?? "localhost";
const port = Deno.env.get("MYSQL_PORT") ?? "3306";
const user = Deno.env.get("MYSQL_USER")!;
const pass = Deno.env.get("MYSQL_PASSWORD")!;
const db = Deno.env.get("MYSQL_DATABASE")!;

export default defineConfig({
    out: "./drizzle",
    schema: "./db/schema.ts",
    dialect: "mysql",
    dbCredentials: {
        url: `mysql://${user}:${pass}@${host}:${port}/${db}`,
    },
});
