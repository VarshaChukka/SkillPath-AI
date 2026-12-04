import {render,screen,fireEvent} from '@testing-library/react';
import {test,expect,vi} from 'vitest';
import {Meter,Slider} from '../components/UI';
test('proficiency meter formats fractional values',()=>{render(<Meter label="Python" value={.65}/>);expect(screen.getByText('65%')).toBeInTheDocument()});
test('slider emits a numeric proficiency',()=>{const change=vi.fn();render(<Slider label="Skill" value={.5} onChange={change}/>);fireEvent.change(screen.getByRole('slider'),{target:{value:'0.75'}});expect(change).toHaveBeenCalledWith(.75)});
