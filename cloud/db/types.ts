import type { InferSelectModel } from "drizzle-orm";

import { bookings, machines } from "./schema.ts";

export type Booking = InferSelectModel<typeof bookings>;
export type Machine = InferSelectModel<typeof machines>;
