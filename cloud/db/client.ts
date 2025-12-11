import { drizzle } from "drizzle-orm/mysql2";
import mysql from "mysql2/promise";

import * as schema from "./schema.ts";
import * as relations from "./relations.ts";
const relationalSchema = { ...schema, ...relations };

const poolConnection = mysql.createPool({
    host: Deno.env.get("MYSQL_HOST") ?? "mysql",
    port: Number(Deno.env.get("MYSQL_PORT") ?? "3306"),
    user: Deno.env.get("MYSQL_USER") ?? "root",
    password: Deno.env.get("MYSQL_PASSWORD") ?? "",
    database: Deno.env.get("MYSQL_DATABASE") ?? "appdb",
    waitForConnections: true,
    connectionLimit: 10,
});

export const db = drizzle(poolConnection, {
    schema: relationalSchema,
    mode: "default",
});
