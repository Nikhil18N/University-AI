/** Home states for the hostel insights (docs/74): the same approved list as backend/app/sru_agent/home_states.py. */
export const TILE_NAMES: Record<string, string> = {
  JK: "Jammu and Kashmir", LA: "Ladakh", PB: "Punjab", HP: "Himachal Pradesh", UK: "Uttarakhand", CH: "Chandigarh",
  HR: "Haryana", DL: "Delhi", UP: "Uttar Pradesh", BR: "Bihar", SK: "Sikkim", AS: "Assam", AR: "Arunachal Pradesh",
  GJ: "Gujarat", RJ: "Rajasthan", MP: "Madhya Pradesh", CG: "Chhattisgarh", JH: "Jharkhand", WB: "West Bengal",
  ML: "Meghalaya", NL: "Nagaland", MN: "Manipur", DH: "Dadra and Nagar Haveli and Daman and Diu", MH: "Maharashtra",
  TG: "Telangana", OD: "Odisha", TR: "Tripura", MZ: "Mizoram", GA: "Goa", KA: "Karnataka", AP: "Andhra Pradesh",
  LD: "Lakshadweep", KL: "Kerala", TN: "Tamil Nadu", PY: "Puducherry", AN: "Andaman and Nicobar Islands",
};

/** The approved home states for the leads filter, alphabetically, then Outside India. */
export const HOME_STATE_NAMES: string[] = [...Object.values(TILE_NAMES)].sort((a, b) => a.localeCompare(b)).concat("Outside India");

