import { Suspense } from "react";
import { Lista } from "@/componentes/Lista";

export default function Problemas() {
  return <Suspense><Lista key="problema" tipo="problema" /></Suspense>;
}
