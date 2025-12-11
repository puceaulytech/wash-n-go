import { relations } from "drizzle-orm";

import { laundromats, machines } from "./schema.ts";

export const machinesRelations = relations(machines, ({ one }) => ({
    laundromat: one(laundromats, {
        fields: [machines.laundromatId],
        references: [laundromats.id],
    }),
}));

export const laundromatsRelations = relations(laundromats, ({ many }) => ({
    machines: many(machines),
}));
