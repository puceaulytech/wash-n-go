import type { InferInsertModel, InferSelectModel } from "drizzle-orm";

import { bookings, laundromats, machines, users } from "./schema.ts";

export type Booking = InferSelectModel<typeof bookings>;
export type Laundromat = InferSelectModel<typeof laundromats>;
export type NewMachine = InferInsertModel<typeof machines>;
export type Machine = InferSelectModel<typeof machines>;
export type User = InferSelectModel<typeof users>;
