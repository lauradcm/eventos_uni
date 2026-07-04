import type { FieldErrors, FieldValues, Resolver } from 'react-hook-form';
import type { ZodType } from 'zod';

// `@hookform/resolvers` (el puente oficial react-hook-form <-> zod) no está
// instalado y no viene transitivamente con nada del scaffold de Fase 0 — y
// esta fase no agrega dependencias nuevas. Este resolver hace lo mismo que
// `@hookform/resolvers/zod` (mapear `ZodError.issues` al formato de
// `FieldErrors` de react-hook-form) sin la dependencia extra.
export function zodResolver<T extends FieldValues>(schema: ZodType<T>): Resolver<T> {
  return async (values) => {
    const result = schema.safeParse(values);
    if (result.success) {
      return { values: result.data, errors: {} };
    }

    const errors: FieldErrors<T> = {};
    for (const issue of result.error.issues) {
      const path = issue.path.join('.') as keyof T & string;
      if (!errors[path]) {
        (errors as Record<string, unknown>)[path] = { type: issue.code, message: issue.message };
      }
    }
    return { values: {}, errors };
  };
}
