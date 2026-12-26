import type {InputHTMLAttributes} from "react";
export function Input({className="",...props}:InputHTMLAttributes<HTMLInputElement>){return <input className={`h-10 w-full rounded-lg border border-[#dce4dc] bg-white px-3 text-sm outline-none placeholder:text-[#8a9890] focus-visible:ring-2 focus-visible:ring-[#789581] ${className}`} {...props}/>}
