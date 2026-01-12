import {
    bigint,
    boolean,
    datetime,
    decimal,
    mysqlEnum,
    mysqlTable,
    serial,
    tinyint,
    varchar,
} from "drizzle-orm/mysql-core";

export const users = mysqlTable("users", {
    id: serial().primaryKey().autoincrement(),
    name: varchar({ length: 255 }).notNull(),
    email: varchar({ length: 255 }).notNull().unique(),
    isAdmin: boolean("is_admin").notNull().default(false),
    score: tinyint().notNull().default(30),
});

export const laundromats = mysqlTable("laundromats", {
    id: serial().primaryKey().autoincrement(),
    name: varchar({ length: 255 }).notNull(),
    address: varchar({ length: 255 }).notNull(),
    apiKey: varchar("api_key", { length: 255 }).notNull(),
    fiwareRegistered: boolean("fiware_registered").notNull().default(false),
});

export const machineType = mysqlEnum("machine_type", ["washing", "drying"]);

export const machines = mysqlTable("machines", {
    id: serial().primaryKey(),
    type: machineType.notNull(),
    laundromatId: bigint("laundromat_id", { mode: "number", unsigned: true })
        .references(() => laundromats.id, { onDelete: "cascade" })
        .notNull(),
    cyclePrice: decimal("cycle_price", {
        precision: 5,
        scale: 2,
        mode: "number",
    }).notNull(),
    fiwareRegistered: boolean("fiware_registered").notNull().default(false),
});

export const bookingState = mysqlEnum("booking_state", [
    "created",
    "ongoing",
    "completed",
    "missed",
]);

export const bookings = mysqlTable("bookings", {
    id: serial().primaryKey().autoincrement(),
    machineId: bigint("machine_id", { mode: "number", unsigned: true })
        .references(() => machines.id, { onDelete: "cascade" })
        .notNull(),
    userId: bigint("user_id", { mode: "number", unsigned: true })
        .references(() => users.id, { onDelete: "set null" }),
    start: datetime("start", { mode: "string" }).notNull(),
    end: datetime("end", { mode: "string" }).notNull(),
    state: bookingState.notNull().default("created"),
});
