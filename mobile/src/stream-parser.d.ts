export function createEventParser(onEvent: (event: string, data: any) => void): (chunk: string) => void;
