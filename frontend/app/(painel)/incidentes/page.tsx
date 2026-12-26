import { Suspense } from "react";
import { Lista } from "@/componentes/Lista";

export default function Incidentes() {
  return <Suspense><Lista key="incidente" tipo="incidente" /></Suspense>;
}
