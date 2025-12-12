import {
    boolean,
    datetime,
    int,
    mysqlEnum,
    mysqlTable,
    serial,
    varchar,
} from "drizzle-orm/mysql-core";

export const users = mysqlTable("users", {
    id: serial().primaryKey().autoincrement(),
    name: varchar({ length: 255 }).notNull(),
    email: varchar({ length: 255 }).notNull().unique(),
    isAdmin: boolean("is_admin").notNull().default(false),
});

export const laundromats = mysqlTable("laundromats", {
    id: serial().primaryKey().autoincrement(),
    name: varchar({ length: 255 }).notNull(),
    address: varchar({ length: 255 }).notNull(),
});

export const machineType = mysqlEnum("machine_type", ["washing", "drying"]);

export const machines = mysqlTable("machines", {
    id: serial().primaryKey(),
    type: machineType.notNull(),
    laundromatId: int("laundromat_id")
        .references(() => laundromats.id, { onDelete: "cascade" })
        .notNull(),
});

export const bookings = mysqlTable("bookings", {
    id: serial().primaryKey().autoincrement(),
    machineId: int("machine_id")
        .references(() => machines.id, { onDelete: "cascade" })
        .notNull(),
    userId: int("user_id")
        .references(() => users.id, { onDelete: "set null" }),
    start: datetime("start", { mode: "string" }).notNull(),
    end: datetime("end", { mode: "string" }).notNull(),
});
