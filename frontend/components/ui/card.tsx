import type {HTMLAttributes} from "react";
export function Card({className="",...props}:HTMLAttributes<HTMLDivElement>){return <div className={`rounded-xl border border-[#e5e9e4] bg-white ${className}`} {...props}/>}
export function CardHeader({className="",...props}:HTMLAttributes<HTMLDivElement>){return <div className={`p-5 pb-3 ${className}`} {...props}/>}
export function CardContent({className="",...props}:HTMLAttributes<HTMLDivElement>){return <div className={`p-5 pt-2 ${className}`} {...props}/>}
