import { relations } from "drizzle-orm";

import { bookings, laundromats, machines, users } from "./schema.ts";

export const machinesRelations = relations(machines, ({ many, one }) => ({
    laundromat: one(laundromats, {
        fields: [machines.laundromatId],
        references: [laundromats.id],
    }),
    bookings: many(bookings),
}));

export const laundromatsRelations = relations(laundromats, ({ many }) => ({
    machines: many(machines),
}));

export const usersRelations = relations(users, ({ many }) => ({
    bookings: many(bookings),
}));

export const bookingsRelations = relations(bookings, ({ one }) => ({
    booker: one(users, {
        fields: [bookings.userId],
        references: [users.id],
    }),
    machine: one(machines, {
        fields: [bookings.machineId],
        references: [machines.id],
    }),
}));
